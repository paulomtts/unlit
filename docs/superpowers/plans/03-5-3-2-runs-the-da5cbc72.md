# 03.5.3.2 runs: the milestone's integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `IntegrationService.integrate` folds every story tip of a milestone into `<prefix>-integrate` in integrate order, hands a conflicting tip to the `integrate` resolver under a synthetic "Integrate" story, verifies the integrated branch once, and answers `IntegrateSuccess` or `IntegrateEscalation`.

**Architecture:** Three new files in `unlit/modules/runs/`: the outcome values (`domain/integration.py`), the pure rules (story/subtask rows, the two texts; `application/logic/milestone_integration.py`) and the service (`application/services/integration_service.py`) over the existing ports `WorkflowSteps`, `SubtaskWalker`, `RunRecords`. No port, fake, adapter, controller use case or `workflow` change. A new test map `docs/project/engine-test-map/test_integration.md` maps `am`'s `tests/test_integration.py`.

**Tech Stack:** Python 3.13, `uv`, `pytest` (Given/When/Then tables with `pytest.param(..., id=...)`), `ruff`, `xarch check --strict`; pydantic models `StoryRun`/`SubtaskRun`.

**Spec:** `docs/superpowers/specs/03-5-3-2-runs-the-da5cbc72.md` (reproduced verbatim below, its headings nested under "The spec").

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen; the pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`, `74cc2a0`) is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. No test skipped or marked expected to fail; no test asserts on the wall clock; no test reaches a private name.
- No port, no fake method, no `workflow` use case and no adapter is added; `merge_order`, `integration_branch`, `BasesService`, the ports and the fakes are not changed.
- No `Path.resolve` (or `.absolute()`, `.expanduser()`) in the service: the profile forbids it; a relative `repo_dir` is refused by `worktree_for` with `ValueError`.
- Texts carried verbatim from `am`'s `integration.py`; none names `am`, `brd` or `AM_`.
- `docs/project/engine-deviations.md` is not edited (no deviation); README's milestone-5 counts are not this card's; `test_runs.md` Finding 8 is left as it is.
- Ruff line length is 140.

## Review Focus

1. **The same service integrating twice** (a relaunch in one process): "recorded in this call" must not leak between calls, so a second conflicting pass records the Integrate story `started` again before its subtask. Pinned in Task 3 by `test_a_second_integrate_on_the_same_service_records_the_integrate_story_again`.
2. **A census handed over as a one-shot iterator** (the signature takes `Iterable[StoryPlan]`): the service must read it exactly once (only `merge_order` reads it) and still merge every tip. Pinned in Task 3 by the row `a one-shot iterator of stories is read once`.
3. **The final verification refused by the workflow** (`verify_suite` raises `ValueError`, e.g. a worktree that is not a folder): the error propagates after the merges, untouched, and nothing is re-recorded. Pinned in Task 3 by the row `a refused final verification propagates after the merges`.
4. **A checkpoint mismatch from the walker** (`CheckpointMismatchError`): propagates untouched, the Integrate story left `started`. Pinned in Task 3 by the row `a checkpoint mismatch propagates`.
5. **A walk end with no phase and no detail** (`WalkEnd("escalated")`): the person-facing text must still render, as `phase None ended escalated (None)`, not crash. Pinned in Task 2 by the row `an escalation with no phase and no detail` of `test_the_integrate_resolver_detail_is_whole`.

---

## The spec (verbatim, headings nested under this section)

### 03.5.3.2 runs: the milestone's integration — design spec

Card `da5cbc72` (story S3 "Bases and integration", `1c61cb95`), after card `b97774ca` (merged bases). Source: `am` at
`74cc2a0`, `src/agent_manager/integration.py` (261 lines) and `tests/test_integration.py` (13 test functions).

Parent designs, which bind this card:

- Milestone 5 spec, `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` ("M5"): §3 l. 54-91 (where
  the code goes; the ports `RunRecords`, `SubtaskWalker`, `WorkflowSteps` l. 64-70; a port lands with its first user
  l. 79-80; one service for the integration l. 81-84), §4 l. 95-97 (the engine speaks as `unlit`), §6 l. 124-135 (how
  the tests come over), §8 l. 195-197 (services tested directly before S8; controller use cases land with the last card
  of the story that makes them possible), §10 Call 2 l. 210-211 (`runs` reaches git only through `workflow`).
- Phase design, `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` ("P3"): §5 l. 112-119 (identity
  wording), §6 l. 135-162 (modules reached through an adapter of their own; a split moves code, never changes what it
  does), §7 l. 177-199 (tests reshaped to the repository's rules, the test map, findings).
- The bases card's spec, `docs/superpowers/specs/03-5-3-1-runs-merged-b97774ca.md` ("B"): §1.1 (no adapter can be built:
  the import cycle of `docs/project/engine-test-map/test_runs.md` Finding 4), §3.3 (the three ports' contracts), §3.4
  (the three fakes), §4 D1-D3 (synchronous service, no `run_id`, errors not results from the ports).

#### 1. What this card delivers

A sequence, `IntegrationService.integrate`, that does what `am`'s `integrate_milestone` does: fold every story tip of a
milestone into one local branch `<prefix>-integrate`, in integrate order, hand a conflicting tip to the `integrate`
resolver under a synthetic "Integrate" story, verify the integrated branch once, and report the outcome as a value
(`IntegrateSuccess` or `IntegrateEscalation`), never as an exception.

It is built from what is already in `runs` and nothing new outside it:

- `integration_branch` and `merge_order` are already in `application/logic/integration_order.py` (tested by
  `tests/modules/runs/application/logic/test_integration_order.py`); this card uses them and does not redo them. It
  closes `test_runs.md` Finding 8 by mapping their `test_integration` rows.
- The ports `WorkflowSteps` (`merge_tip`, `verify_suite`), `SubtaskWalker` (`walk_integrate`) and `RunRecords`
  (`record_story`, `record_subtask`), their fakes (`tests/fakes/fake_workflow_steps.py`, `fake_subtask_walker.py`,
  `fake_run_records.py`), `TipMerge`, `SuiteVerdict`, `WalkEnd` (`domain/steps.py`), `UnfinishedMergeError`
  (`domain/errors.py`), `worktree_for` (`logic/worktree_path.py`) and `resolver_context` (`logic/merged_base.py`) all
  exist. **No port, no fake method, no `workflow` use case and no adapter is added.** The ports already have a user
  (`BasesService`), so the dead-code guard is satisfied.
- No adapter, for the reason of B §1.1 (the open import cycle, `test_runs.md` Finding 4); the service is reached with
  fakes only, as `BasesService` is. No controller use case (M5 l. 195-197; the wiring into the milestone run is S6's).

#### 2. Behaviour of `IntegrationService.integrate`

`IntegrationService(steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords)`: all three required (`am`
always had its store and runner factory).

`integrate(stories: Iterable[StoryPlan], *, repo_dir: Path, base_branch: str, branch_prefix: str, commands:
Sequence[str], allow_no_verification: bool) -> IntegrateSuccess | IntegrateEscalation`

Synchronous (B D1). No `store`, `run_id`, `runner_factory` (B D2: the walker and the records are bound to their run;
`test_runs.md` Finding 5). `StoryPlan` is `domain/census.py`. Below, `branch = integration_branch(branch_prefix)`,
`worktree = worktree_for(repo_dir, branch)`, `suite = tuple(commands)`.

Steps, in this order; each is observable as the order of the port calls in one shared journal:

1. `repo_dir` relative: `worktree_for` raises `ValueError`; no port is called. (`am` resolved a relative path; `unlit`
   takes it absolute, as `BasesService` and `worktree_for` do, `test_runs.md` Finding 3.)
2. **Merge loop**, for each `(story, tip)` of `merge_order(stories, branch_prefix, base_branch)` (stories with no
   subtasks are left out; blockers first, census order within a level): `steps.merge_tip(repo_dir, worktree, branch,
   base_branch, tip)`. The workflow's `MergeTip` creates or reuses the integration worktree from `base_branch`; the
   service calls no `ensure_worktree` and no `ref_exists`.
   - `UnfinishedMergeError` from the port: return `IntegrateEscalation(story=story.id, files=(), detail=str(error))`.
     Nothing is walked; nothing is recorded, except that if the Integrate story was recorded earlier in this pass it is
     re-recorded `escalated` first (the same `escalate` rule as below). The message is `workflow`'s and already tells a
     person to finish the merge in the worktree and relaunch.
   - A conflict (`TipMerge.conflict`): the first conflict of this call records the Integrate story
     (`records.record_story(integrate_story(branch))`, before any subtask); then, for this tip,
     `records.record_subtask("integrate", integrate_subtask(story.id, branch, base_branch, worktree))`, then
     `walker.walk_integrate(story_id="integrate", subtask=<that subtask>, repo_dir=repo_dir, commands=suite,
     extra_context=resolver_context(tip, merge.files, suite, allow_no_verification), stop=None, resume_from=None)`.
     A `WalkEnd` whose status is not `done` (`escalated`, or `stopped`) escalates:
     `IntegrateEscalation(story=story.id, files=merge.files, detail=integrate_resolver_detail(tip, branch, worktree,
     end))`, the Integrate story re-recorded `escalated` first. A `done` walk appends `story.id` to `resolved`.
   - Every story that gets past this point (clean, already merged, or resolved) appends `story.id` to `merged`.
     `TipMerge.already_merged` is not reported separately (`am` did not).
3. **Final verification**, once, after the loop, even when every tip was already merged and even when no story had a
   tip: `steps.verify_suite(worktree, suite, allow_no_verification)`, judged by `final_verification_failure(worktree,
   verdict)`:
   - `missing`: the verdict's detail alone (`workflow`'s caller-provided "no full-suite command is available ..." text,
     `unlit/modules/workflow/application/logic/gates.py`);
   - `failed`: `"the integrated branch failed its final verification in {worktree}: {detail}"`;
   - `verified` (which includes an empty suite with the opt-out; `VerifySuite` runs nothing then): no failure.
   A failure returns `IntegrateEscalation(story=None, files=(), detail=<that text>)`, the Integrate story re-recorded
   `escalated` first if it was recorded.
4. **Success**: if the Integrate story was recorded in this call, `records.record_story(integrate_story(branch,
   "done"))`; return `IntegrateSuccess(branch=branch, worktree=worktree, merged=tuple(merged),
   resolved=tuple(resolved))`.

"Recorded in this call" is per call: a second call on a fresh service, or the same service, starts with nothing
recorded (`am`'s `story_recorded` was a local).

Errors a port raises other than `UnfinishedMergeError` (`ValueError` for a refused input, `WorkflowStepError` for a git
failure, a busy repository lock or a suite command that cannot start, including the bad ref of a story whose tip does
not exist; `SubtaskWalkError`; `CheckpointMismatchError`) propagate untouched, as `am`'s `GitError` and engine errors
did. Nothing is walked after one, and a story recorded `started` stays `started` (as in `am`). Integrate never touches the
base branch or a story branch and never pushes: every git write is `merge_tip`'s or the resolver's.

#### 3. Parts and their contracts

Placement was checked with `uv run xarch where`; the planner re-runs it for every file before creating it.

##### 3.1 `runs` domain (unit tier)

`unlit/modules/runs/domain/integration.py` (test `tests/modules/runs/domain/test_integration.py`), in the style of
`domain/bases.py`:

- `INTEGRATE_STORY_ID = "integrate"`, `INTEGRATE_STORY_TITLE = "Integrate"`, `INTEGRATE_PHASE = "integrate"`, each with
  a one-line contract docstring.
- `IntegrateSuccess` (frozen dataclass, fields in this order): `branch: str`, `worktree: Path`, `merged: tuple[str,
  ...]` (story ids whose tip is in `branch`, in merge order, already-merged ones included), `resolved: tuple[str, ...]`
  (story ids a resolver merged; each is in `merged` too).
- `IntegrateEscalation` (frozen dataclass): `story: str | None` (the story whose tip was involved, `None` for the final
  verification), `files: tuple[str, ...]`, `detail: str`, `phase: str = INTEGRATE_PHASE`.

`am` used lists; tuples follow `BaseResult` (reshape, noted in the map, not a deviation: no caller exists yet).

##### 3.2 `runs` pure rules (unit tier)

`unlit/modules/runs/application/logic/milestone_integration.py` (test
`tests/modules/runs/application/logic/test_milestone_integration.py`):

- `integrate_story(branch: str, status: str = "started") -> StoryRun`: `StoryRun(card_id="integrate",
  title="Integrate", level=0, status=status, tip_branch=branch)`.
- `integrate_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun`:
  `SubtaskRun(card_id=story_id, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree)`.
  (The card is the conflicting story's own id, not `base-<id>` as in bases.)
- `integrate_resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str`, `am` l. 173-181 verbatim:
  `"the resolver did not finish merging {tip} into {branch}: phase {end.failed_phase!r} ended {end.status}
  ({end.detail}). The branch and worktree are left as they are in {worktree}; a human must finish the merge there, then
  relaunch."` It differs from `merged_base.resolver_detail` (no "the merged base"), so that one is not reused.
- `final_verification_failure(worktree: Path, verdict: SuiteVerdict) -> str | None`: the three rows of §2 step 3.

`resolver_context` is imported from `logic/merged_base.py`, not copied: its keys are `am`'s integrate keys too
(`merge_tip`, `conflict_files`, then `gate_context`'s four, in that order).

##### 3.3 `runs` service (integration tier)

`unlit/modules/runs/application/services/integration_service.py`: `IntegrationService` as in §2. Its class and method
docstrings state the contract of §2 (what a caller can rely on), not `am`. No `Path.resolve` (the profile forbids it in
services). `am`'s one `#` comment (l. 226-228, why an unfinished merge is escalated untouched) becomes a docstring sentence or is dropped (`no-comments` guard).

#### 4. Decisions

- **D1 Outcome values, not exceptions.** `am` returned `IntegrateSuccess | IntegrateEscalation`; carried. Unlike
  `BasesService`, nothing is raised for a resolver that does not finish, an unfinished merge or a failing suite.
- **D2 No stop, no resume.** `am`'s integrate had neither; the walker is called with `stop=None, resume_from=None`. A
  `stopped` end (only possible if the walker stops on its own) is "not done" and escalates, as in `am`.
- **D3 A missing story tip is not pre-checked.** `am` let the bad ref surface from the merge as a `GitError`; here the
  port raises `WorkflowStepError` and it propagates, earlier tips already merged (a relaunch re-merges nothing). Bases
  pre-checks with `ref_exists`; integrate does not, and changing that would change which errors a caller sees. Carried,
  written as a finding for the maintainer, not a deviation.
- **D4 The empty-suite judgment is `workflow`'s.** `am`'s `_final_verification` called `verification_gate` then
  `run_suite`; `VerifySuite` (card `b97774ca`) does both and answers a verdict (README l. 1298-1299 already lists it for
  `integration.py:100`). The service only maps the verdict to the text.
- **No deviation.** No obvious, fixable defect was found; `docs/project/engine-deviations.md` is not edited.

#### 5. Identity wording

None of `integration.py`'s texts names `am`, `brd` or `AM_`; they are carried verbatim.

#### 6. Tests

Tier is decided by the folder (`docs/project/testing.md`). No test reaches a private name; no test asserts on the wall
clock; nothing is skipped or marked expected to fail.

| Test file | Tier | Why this tier | What it proves |
|---|---|---|---|
| `tests/modules/runs/domain/test_integration.py` | unit | domain values | the three constants; `IntegrateSuccess` and `IntegrateEscalation` fields in order, frozen, `phase` defaults to `"integrate"` |
| `tests/modules/runs/application/logic/test_milestone_integration.py` | unit | pure rules | `integrate_story` default and `done`/`escalated` rows; `integrate_subtask`; `integrate_resolver_detail` whole for an `escalated` and a `stopped` end; `final_verification_failure` rows `verified`→`None`, `missing`→detail alone, `failed`→the whole text naming the worktree |
| `tests/modules/runs/application/services/test_integration_service.py` | integration | the service's use case driven directly with the three fakes (M5 l. 195-197; precedent `test_bases_service.py`) | one table `test_integrate` with `given` (the fakes' scripts), `when` (the arguments), `then` (the outcome value, or the raised error's class and message) and `journal` (the exact ordered port calls, one shared journal across the three fakes); rows below |

Fixture shape: copy `test_bases_service.py` (constants `REPO = Path("/w/repo")`, prefix `m7`, base `main`, `BRANCH =
"m7-integrate"`, `WT = worktree_for(REPO, BRANCH)` spelled out as a literal path, stories from
`tests/modules/runs/builders.py`, tips computed with `story_tip` or written as the literal branches `task_branch`
yields). Census `[B (blocked by A), C, EMPTY, A]` gives merge order C, A, B (`am`'s `_clean_milestone`).

Rows of `test_integrate` (ids are the outcome sentences, one per line):

1. clean tips merge in level then census order and walk nothing: `IntegrateSuccess(branch, WT, merged=(C, A, B),
   resolved=())`; journal three `merge_tip` (C, A, B tips, each with `REPO`, `WT`, `BRANCH`, `main`) then one
   `verify_suite(WT, SUITE, False)`; no record, no walk; the empty story is not merged.
2. a failing final verification escalates after the merges: `IntegrateEscalation(None, (), "the integrated branch
   failed its final verification in {WT}: verification failed: ...")`; all three merges in the journal before it.
3. empty commands without the opt-out escalate after merging: verdict `missing` with the gate's text; detail is that
   text alone; `verify_suite` called with `()` and `False`.
4. empty commands with the opt-out skip the final check: `IntegrateSuccess`, `verify_suite` called with `()` and
   `True`.
5. an already integrated milestone is a no-op: every merge answers already merged; `merged == (C, A, B)`,
   `resolved == ()`, nothing recorded or walked, the final verification still asked.
6. a missing story tip propagates the workflow's error: `merge_tip` for that tip raises `WorkflowStepError`; it is
   raised untouched, nothing walked or recorded, `verify_suite` not called.
7. a merge already in progress escalates without walking: the first `merge_tip` raises `UnfinishedMergeError(str(WT),
   msg)`; `IntegrateEscalation(story=<first story>, files=(), detail=msg)`; no record, no walk, no verify, no later
   merge.
8. a conflict is resolved under the Integrate story: journal `record_story(integrate_story(BRANCH))`,
   `record_subtask("integrate", integrate_subtask(B, BRANCH, "main", WT))`, `walk_integrate("integrate", that subtask,
   REPO, SUITE, {"merge_tip": <B's tip>, "conflict_files": [files], "suite_cmds": [...], "allow_no_verification":
   False, "caller_provided": False, "provided_verification": None}, None, None)`, `verify_suite`, then
   `record_story(integrate_story(BRANCH, "done"))`; `merged == (A, B)`, `resolved == (B,)`.
9. a resolver that does not finish escalates and leaves the merge for a person: `WalkEnd("escalated", "resolve", "MERGE_HEAD
   exists")`; `IntegrateEscalation(B, files, integrate_resolver_detail(...))`; journal ends with
   `record_story(integrate_story(BRANCH, "escalated"))`; no verify.
10. a stopped resolver walk escalates the same way (status `stopped` in the detail).
11. two conflicting tips walk once each under one Integrate story: story recorded once, then subtask B, walk B,
    subtask C, walk C, verify, story `done`; `resolved == (B, C)`.
12. a relaunch after a person finished the merge succeeds without walking: B's merge answers already merged;
    `merged == (A, B)`, `resolved == ()`, nothing recorded.
13. a failing final verification after a resolved conflict re-records the Integrate story escalated
    (`IntegrateEscalation(None, (), ...)`; last journal entry `record_story(... "escalated")`).
14. a merge in progress after a resolved conflict re-records the Integrate story escalated (A conflicts and is resolved,
    B raises `UnfinishedMergeError`).
15. a walker's `SubtaskWalkError` propagates untouched, the story left `started` (no re-record).
16. a relative repository is refused before any port is called (`ValueError`).
17. no story with a tip still verifies once and succeeds with `merged == ()` (census of one empty story).

#### 7. The test map

Create `docs/project/engine-test-map/test_integration.md` in the layout of `test_bases.md` (Source line naming card
`da5cbc72`; Abbreviations: `IS` the service test, `MI` the logic test, `DI` the domain test, `IO`
`test_integration_order.py`; `## Findings`; `## Where each name went`; `## Tests` with one row for each of the 13 `am`
tests, line numbers in the `:NNN` style; `## Added` for the tests with no `am` test behind them). Every non-`left` row
names a test that exists; every Findings entry ends with its closing (the meta-tests enforce both). README's milestone-5
counts are S10's (card `8e08ce72`), not this card's.

| `am` test | verdict | `unlit` |
|---|---|---|
| `test_clean_tips_merge_in_level_then_census_order_and_dispatch_no_agent:375` | reshaped | `IS` row 1; `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` (Finding 2) |
| `test_a_failing_final_verification_escalates_after_the_merges:404` | reshaped | `IS` row 2, `MI` |
| `test_empty_commands_without_the_opt_out_escalate_after_merging:425` | reshaped | `IS` row 3, `MI`; the text is `VerifySuite`'s (`test_verify_suite.py`) |
| `test_empty_commands_with_the_opt_out_skip_the_final_check:443` | reshaped | `IS` row 4 |
| `test_an_already_integrated_milestone_is_a_no_op:459` | reshaped | `IS` row 5 (Finding 2) |
| `test_a_missing_story_tip_propagates_the_git_error:483` | reshaped | `IS` row 6 (Finding 4) |
| `test_a_merge_already_in_progress_escalates_without_dispatching:511` | reshaped | `IS` row 7 (Finding 2) |
| `test_a_conflict_resolves_the_same_way_on_the_pygents_engine:551` | reshaped | `IS` row 8; the engine angle is `workflow`'s (Finding 3) |
| `test_resolve_conflict_walks_integrate_with_the_same_arguments:633` | reshaped | `IS` row 8's journal, `MI` (`integrate_subtask`) |
| `test_a_refusing_resolver_escalates_and_leaves_merge_head_in_place:683` | reshaped | `IS` row 9 (Finding 2) |
| `test_two_conflicting_tips_dispatch_once_each_under_one_integrate_story:714` | reshaped | `IS` row 11 |
| `test_a_relaunch_after_a_human_finished_the_merge_succeeds_without_dispatch:747` | reshaped | `IS` row 12 (Finding 2) |
| `test_integration_source_never_imports_cli:806` | left | `runs/application/` may not import `cli/`, held by `xarch check --strict` |

Findings (each ends with its closing):

1. No adapter carries `WorkflowSteps`, `SubtaskWalker` or `RunRecords` to `workflow`'s and `runstore`'s controllers
   ([test_bases.md](test_bases.md#findings) Finding 1, the cycle of [test_runs.md](test_runs.md#findings) Finding 4);
   `IntegrationService` is reached only with fakes. The maintainer's call.
2. Integrate over real git (the merge commits' order, the base and story branches untouched, `MERGE_HEAD` left in
   place, a person's commit kept on relaunch, the suite run in the integration worktree) is proved here as the calls
   integrate makes and the answers it reads; that git answers as scripted is `workflow`'s `test_merge_tip` table and
   the `git`-tier `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`; end to end, the
   replay.
3. That the Integrate story, its subtasks and the resolver's phases land in a real store and rebuild from events
   (`am` checked `rebuild_from_events` and a checkpoint) needs the adapters of Finding 1; the order of the calls is
   proved here, the store's upsert by `runstore`, the walk by `workflow`. The maintainer's call.
4. A story whose tip does not exist surfaces as the workflow's `WorkflowStepError` from the merge, after earlier tips
   were merged, where bases refuses up front with `ref_exists`; carried from `am` (D3). The maintainer's call.
5. `integrate` takes no `store`, `run_id` or `runner_factory`: the walker and the records are bound to their run. None,
   by design.
6. `integration_branch` and `merge_order` were brought over earlier ([test_runs.md](test_runs.md#findings) Finding 8);
   their behaviour in this file's tests maps to `IO`. None, by design.

`## Where each name went`: `PHASE`, `INTEGRATE_STORY_ID`, `INTEGRATE_STORY_TITLE`, `IntegrateSuccess`,
`IntegrateEscalation` → `domain/integration.py` (`PHASE` as `INTEGRATE_PHASE`; lists as tuples); `IntegrateOutcome` →
the return annotation of `IntegrationService.integrate`; `integration_branch`, `merge_order` →
`logic/integration_order.py`; `_final_verification` → `VerifySuite` (the judgment) and
`logic/milestone_integration.final_verification_failure` (the text); `_resolver_detail` →
`logic/milestone_integration.integrate_resolver_detail`; the story and subtask rows of `integrate_milestone` and
`_resolve_conflict` → `integrate_story`, `integrate_subtask`; `_resolve_conflict`, `integrate_milestone` →
`IntegrationService.integrate` over `WorkflowSteps.merge_tip`/`verify_suite`, `SubtaskWalker.walk_integrate`,
`RunRecords`; the test file's `Repo`, `FakeResolver`, `FakeFactory`, `_FakeAdapter`, `_RecordingStore`, `_stub_walk`,
`_cli_imports` → not brought over (the fakes of `tests/fakes/` stand for them).

In `test_runs.md`, Finding 8 already ends "Closed by card `da5cbc72`"; leave it as it is.

#### 8. Out of scope

- Every adapter over another module's controller (Finding 1).
- Wiring integrate into the milestone run, the run's status from the outcome, the board comment of an escalation
  (`orchestrate.py`; S5/S6 cards).
- A controller use case or contract type for integrate (S6/S8).
- Any change to `merge_order`, `integration_branch`, `BasesService`, the ports or the fakes, or to `workflow`.
- `tests/scenario/` (frozen) and the replay of the `integrate_*` scenarios (S9).

---

## File structure

| File | Create/Modify | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/integration.py` | Create | the three constants and the two outcome values |
| `tests/modules/runs/domain/test_integration.py` | Create | unit: constants, fields in order, frozen, `phase` default |
| `unlit/modules/runs/application/logic/milestone_integration.py` | Create | `integrate_story`, `integrate_subtask`, `integrate_resolver_detail`, `final_verification_failure` |
| `tests/modules/runs/application/logic/test_milestone_integration.py` | Create | unit: every rule, every text whole |
| `unlit/modules/runs/application/services/integration_service.py` | Create | `IntegrationService.integrate`, the sequence over the three ports |
| `tests/modules/runs/application/services/test_integration_service.py` | Create | integration: one `test_integrate` table over the three fakes sharing one journal, plus the reuse test |
| `docs/project/engine-test-map/test_integration.md` | Create | the test map of `am`'s `tests/test_integration.py` |

Placement was checked with `uv run xarch where <path>` for every file above (domain/ → unit tier; application/logic/ →
unit tier; application/services/ → integration tier, may import `tests/fakes/`; test code from `tests/modules/runs/`
only). Re-run it before creating each file; if it disagrees with this plan, stop and say so.

Facts the tasks rely on (all already in the tree, read before writing this plan):

- `unlit/modules/runs/domain/models.py`: `Status` (an `Annotated` `Literal` of `pending`, `started`, `done`, `failed`,
  `escalated`, `stopped`, `canceled`), `StoryRun(card_id, title, level, status="pending", tip_branch=None, subtasks=[])`,
  `SubtaskRun(card_id, branch, base_branch, status="pending", worktree_path=None, phases=[])`; both pydantic, compare by
  value.
- `unlit/modules/runs/domain/steps.py`: `TipMerge(conflict, already_merged, files)`, `SuiteVerdict(kind, detail="")`,
  `WalkEnd(status, failed_phase=None, detail=None)`.
- `unlit/modules/runs/domain/errors.py`: `UnfinishedMergeError(worktree: str, message: str)`, `WorkflowStepError`,
  `SubtaskWalkError`, `CheckpointMismatchError`.
- `unlit/modules/runs/application/logic/integration_order.py`: `integration_branch(prefix) -> f"{prefix}-integrate"`,
  `merge_order(stories, prefix, base_branch) -> list[tuple[StoryPlan, str]]`.
- `unlit/modules/runs/application/logic/worktree_path.py`: `worktree_for(repo_dir, branch)`; relative `repo_dir` raises
  `ValueError("worktree_for needs an absolute repo_dir, got PosixPath('repo')")`.
- `unlit/modules/runs/application/logic/merged_base.py`: `resolver_context(tip, files, commands, allow_no_verification)
  -> {"merge_tip", "conflict_files", "suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"}`.
- Fakes: `FakeWorkflowSteps(merges=..., verdict=..., journal=...)` journals `("merge_tip", repo_dir, worktree,
  integration_branch, base_branch, tip)` and `("verify_suite", worktree, commands, allow_no_verification)`;
  `FakeSubtaskWalker(ends, journal)` journals `("walk_integrate", story_id, subtask, repo_dir, commands,
  dict(extra_context), stop, resume_from)`; `FakeRunRecords(journal)` journals `("record_story", story)` and
  `("record_subtask", story_id, subtask)`. A scripted exception is raised after the call is journalled.
- With prefix `m7` and base `main`, the stories of Task 3 have these tips (computed with `merge_order`):
  story `0000000a-…` → `m7/task-task-aaaa0001-aaaa0001`, `0000000b-…` → `m7/task-task-bbbb0001-bbbb0001`,
  `0000000c-…` → `m7/task-task-cccc0001-cccc0001`; census `[B (blocked by A), C, EMPTY, A]` merges in the order C, A, B;
  `worktree_for(Path("/w/repo"), "m7-integrate") == Path("/w/repo/.claude/worktrees/m7-integrate")`.

---

### Task 1: The integration's outcome values (unit tier)

**Files:**
- Create: `unlit/modules/runs/domain/integration.py`
- Test: `tests/modules/runs/domain/test_integration.py`

**Interfaces:**
- Consumes: nothing new.
- Produces: `INTEGRATE_STORY_ID: str = "integrate"`, `INTEGRATE_STORY_TITLE: str = "Integrate"`,
  `INTEGRATE_PHASE: str = "integrate"`; `IntegrateSuccess(branch: str, worktree: Path, merged: tuple[str, ...],
  resolved: tuple[str, ...])`; `IntegrateEscalation(story: str | None, files: tuple[str, ...], detail: str, phase: str =
  INTEGRATE_PHASE)`. Both frozen dataclasses, fields in exactly this order.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/modules/runs/domain/test_integration.py` first (unit tier, may import `runs/domain/`).
Create `tests/modules/runs/domain/test_integration.py`:

```python
import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.domain.integration import (
    INTEGRATE_PHASE,
    INTEGRATE_STORY_ID,
    INTEGRATE_STORY_TITLE,
    IntegrateEscalation,
    IntegrateSuccess,
)

WT = Path("/w/repo/.claude/worktrees/m7-integrate")


def test_the_integrate_story_and_phase_are_named_integrate():
    assert (INTEGRATE_STORY_ID, INTEGRATE_STORY_TITLE, INTEGRATE_PHASE) == ("integrate", "Integrate", "integrate")


@pytest.mark.parametrize("value, names, values, field", [
    pytest.param(IntegrateSuccess("m7-integrate", WT, ("a", "b"), ("b",)), ["branch", "worktree", "merged", "resolved"],
                 ("m7-integrate", WT, ("a", "b"), ("b",)), "branch", id="a success"),
    pytest.param(IntegrateEscalation("b", ("src/app.py",), "the resolver gave up"), ["story", "files", "detail", "phase"],
                 ("b", ("src/app.py",), "the resolver gave up", "integrate"), "detail",
                 id="an escalation whose phase defaults to integrate"),
    pytest.param(IntegrateEscalation(None, (), "red", "other"), ["story", "files", "detail", "phase"],
                 (None, (), "red", "other"), "story", id="an escalation of the final verification names no story"),
])
def test_each_outcome_keeps_its_fields_in_order_and_is_frozen(value, names, values, field):
    assert ([each.name for each in dataclasses.fields(value)], dataclasses.astuple(value)) == (names, values)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/modules/runs/domain/test_integration.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.integration'`.

- [ ] **Step 3: Write minimal implementation**

Run `uv run xarch where unlit/modules/runs/domain/integration.py` first. Create
`unlit/modules/runs/domain/integration.py`:

```python
from dataclasses import dataclass
from pathlib import Path

INTEGRATE_STORY_ID = "integrate"
"""The story every integrate resolver's subtask hangs from."""

INTEGRATE_STORY_TITLE = "Integrate"
"""The title of the `integrate` story."""

INTEGRATE_PHASE = "integrate"
"""The `phase` every integrate escalation names."""


@dataclass(frozen=True)
class IntegrateSuccess:
    """Every story tip is in `branch`, checked out at `worktree`, and its final verification passed or was opted out.

    `merged` lists the story ids whose tip is in `branch`, in merge order, already-merged ones included; `resolved` lists
    the story ids whose conflict a resolver merged, each in `merged` too.
    """

    branch: str
    worktree: Path
    merged: tuple[str, ...]
    resolved: tuple[str, ...]


@dataclass(frozen=True)
class IntegrateEscalation:
    """Integration stopped; a person reads `detail`, and the worktree is left as it is.

    `story` is the story whose tip was involved, `None` for the final verification; `files` the unmerged files of a
    conflict the resolver did not finish, in git's order, empty otherwise.
    """

    story: str | None
    files: tuple[str, ...]
    detail: str
    phase: str = INTEGRATE_PHASE
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/modules/runs/domain/test_integration.py -q`
Expected: PASS (4 passed).

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `xarch check --strict` reports anything, follow its `fix:` line; never loosen the profile.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/integration.py tests/modules/runs/domain/test_integration.py
git commit -m "feat(runs): the milestone integration's outcome values"
```

---

### Task 2: The integration's pure rules (unit tier)

**Files:**
- Create: `unlit/modules/runs/application/logic/milestone_integration.py`
- Test: `tests/modules/runs/application/logic/test_milestone_integration.py`

**Interfaces:**
- Consumes (Task 1): `INTEGRATE_STORY_ID`, `INTEGRATE_STORY_TITLE` from `unlit.modules.runs.domain.integration`.
- Produces:
  - `integrate_story(branch: str, status: Status = "started") -> StoryRun`
  - `integrate_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun`
  - `integrate_resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str`
  - `final_verification_failure(worktree: Path, verdict: SuiteVerdict) -> str | None`

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/modules/runs/application/logic/test_milestone_integration.py` first. Create it:

```python
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd

BRANCH = "m7-integrate"
WT = Path("/w/repo/.claude/worktrees/m7-integrate")
TIP = "m7/task-task-bbbb0001-bbbb0001"
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
MISSING = "no full-suite command is available for this repo, so nothing downstream could verify this subtask"


@pytest.mark.parametrize("given, status", [
    pytest.param((), "started", id="started by default"),
    pytest.param(("done",), "done", id="done"),
    pytest.param(("escalated",), "escalated", id="escalated"),
])
def test_the_integrate_story_is_level_0_on_the_integration_branch(given, status):
    assert integrate_story(BRANCH, *given) == StoryRun(
        card_id="integrate", title="Integrate", level=0, status=status, tip_branch=BRANCH,
    )


def test_the_integrate_subtask_is_the_conflicting_story_on_the_integration_branch():
    assert integrate_subtask("0000000b", BRANCH, "main", WT) == SubtaskRun(
        card_id="0000000b", branch=BRANCH, base_branch="main", status="started", worktree_path=WT,
    )


@pytest.mark.parametrize("end, whole", [
    pytest.param(WalkEnd("escalated", "resolve", "MERGE_HEAD exists"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase 'resolve' ended"
                 " escalated (MERGE_HEAD exists). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must finish the merge there, then relaunch.",
                 id="an escalated resolver"),
    pytest.param(WalkEnd("stopped", "verify", "stopped before verify"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase 'verify' ended"
                 " stopped (stopped before verify). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must finish the merge there, then relaunch.",
                 id="a stopped resolver"),
    pytest.param(WalkEnd("escalated"),
                 "the resolver did not finish merging m7/task-task-bbbb0001-bbbb0001 into m7-integrate: phase None ended"
                 " escalated (None). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate;"
                 " a human must finish the merge there, then relaunch.",
                 id="an escalation with no phase and no detail"),
])
def test_the_integrate_resolver_detail_is_whole(end, whole):
    assert integrate_resolver_detail(TIP, BRANCH, WT, end) == whole


@pytest.mark.parametrize("verdict, then", [
    pytest.param(SuiteVerdict("verified"), None, id="verified passes"),
    pytest.param(SuiteVerdict("missing", MISSING), MISSING, id="missing is the verdict's detail alone"),
    pytest.param(SuiteVerdict("failed", RED),
                 f"the integrated branch failed its final verification in /w/repo/.claude/worktrees/m7-integrate: {RED}",
                 id="failed names the worktree"),
])
def test_final_verification_failure(verdict, then):
    assert final_verification_failure(WT, verdict) == then
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_milestone_integration.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named
'unlit.modules.runs.application.logic.milestone_integration'`.

- [ ] **Step 3: Write minimal implementation**

Run `uv run xarch where unlit/modules/runs/application/logic/milestone_integration.py` first. Create it:

```python
from pathlib import Path

from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, INTEGRATE_STORY_TITLE
from unlit.modules.runs.domain.models import Status, StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, WalkEnd


def integrate_story(branch: str, status: Status = "started") -> StoryRun:
    """The story every integrate resolver's subtask hangs from: card `integrate`, titled `Integrate`, level 0, its tip
    `branch`, in `status`."""
    return StoryRun(card_id=INTEGRATE_STORY_ID, title=INTEGRATE_STORY_TITLE, level=0, status=status, tip_branch=branch)


def integrate_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask a resolver walks for the conflicting story `story_id`: card `story_id`, on `branch`, cut from
    `base_branch`, in `worktree`."""
    return SubtaskRun(card_id=story_id, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree)


def integrate_resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a resolver that did not finish merging `tip` into `branch` escalated: the phase (as `repr`), the status and
    the detail, and that a person finishes the merge in `worktree`, then relaunches."""
    return (
        f"the resolver did not finish merging {tip} into {branch}: phase {end.failed_phase!r} ended {end.status}"
        f" ({end.detail}). The branch and worktree are left as they are in {worktree}; a human must finish the merge"
        " there, then relaunch."
    )


def final_verification_failure(worktree: Path, verdict: SuiteVerdict) -> str | None:
    """`None` for a `verified` suite; a `missing` one is the verdict's detail alone; a `failed` one says the integrated
    branch failed its final verification in `worktree`, with the verdict's detail."""
    if verdict.kind == "missing":
        return verdict.detail
    if verdict.kind == "failed":
        return f"the integrated branch failed its final verification in {worktree}: {verdict.detail}"
    return None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_milestone_integration.py -q`
Expected: PASS (10 passed).

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/milestone_integration.py tests/modules/runs/application/logic/test_milestone_integration.py
git commit -m "feat(runs): the milestone integration's story, subtask and texts"
```

---

### Task 3: `IntegrationService.integrate` over `WorkflowSteps`, `SubtaskWalker` and `RunRecords` (integration tier)

**Files:**
- Create: `unlit/modules/runs/application/services/integration_service.py`
- Test: `tests/modules/runs/application/services/test_integration_service.py`

**Interfaces:**
- Consumes (Task 1): `INTEGRATE_STORY_ID`, `IntegrateSuccess`, `IntegrateEscalation`. (Task 2): `integrate_story`,
  `integrate_subtask`, `integrate_resolver_detail`, `final_verification_failure`. Existing: `integration_branch`,
  `merge_order` (`logic/integration_order.py`), `worktree_for` (`logic/worktree_path.py`), `resolver_context`
  (`logic/merged_base.py`), the ports `WorkflowSteps.merge_tip`/`verify_suite`, `SubtaskWalker.walk_integrate`,
  `RunRecords.record_story`/`record_subtask`, `UnfinishedMergeError`.
- Produces: `IntegrationService(steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords)` with
  `integrate(stories: Iterable[StoryPlan], *, repo_dir: Path, base_branch: str, branch_prefix: str, commands:
  Sequence[str], allow_no_verification: bool) -> IntegrateSuccess | IntegrateEscalation`. No later task uses it in code.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/modules/runs/application/services/test_integration_service.py` first (integration tier,
may import `tests/fakes/` and test code from `tests/modules/runs/`). Create it. Every row asserts the outcome value (or
the raised error's class name and message) and the exact ordered port calls in the one journal the three fakes share.

```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

REPO = Path("/w/repo")
BRANCH = "m7-integrate"
WT = Path("/w/repo/.claude/worktrees/m7-integrate")
SUITE = ("uv run pytest",)
A_ID, B_ID, C_ID, E_ID = (a_card_uuid(hex8) for hex8 in ("0000000a", "0000000b", "0000000c", "0000000e"))
TIP_A = "m7/task-task-aaaa0001-aaaa0001"
TIP_B = "m7/task-task-bbbb0001-bbbb0001"
TIP_C = "m7/task-task-cccc0001-cccc0001"


def a_task(hex8: str) -> SubtaskPlan:
    return a_subtask_plan(a_card_uuid(hex8), title=f"task {hex8}")


A = a_story_plan(A_ID, subtasks=[a_task("aaaa0001")])
B = a_story_plan(B_ID, [A_ID], subtasks=[a_task("bbbb0001")])
B_FREE = a_story_plan(B_ID, subtasks=[a_task("bbbb0001")])
C = a_story_plan(C_ID, subtasks=[a_task("cccc0001")])
EMPTY = a_story_plan(E_ID, subtasks=[])
CENSUS = (B, C, EMPTY, A)
PAIR = (B, A)
ORDER = (C_ID, A_ID, B_ID)
CLEAN = TipMerge(conflict=False, already_merged=False, files=())
HELD = TipMerge(conflict=False, already_merged=True, files=())
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py", "README.md"))
CONFLICT_C = TipMerge(conflict=True, already_merged=False, files=("docs/c.md",))
DONE = WalkEnd("done")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
FAILED = f"the integrated branch failed its final verification in {WT}: {RED}"
MISSING = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it "
    f"-- resolve the conflict and commit in {WT} -- then relaunch."
)
NO_TIP = f"git merge --no-edit {TIP_A} exited 1: merge: {TIP_A} - not something we can merge"
LEFT = f"The branch and worktree are left as they are in {WT}; a human must finish the merge there, then relaunch."
GAVE_UP = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'resolve' ended escalated (MERGE_HEAD exists)."
    f" {LEFT}"
)
PARKED = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'verify' ended stopped (stopped before verify)."
    f" {LEFT}"
)


@dataclass(frozen=True)
class Given:
    """The fakes' scripts: each tip's merge, the walker's ends in order, and the suite's verdict."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {TIP_A: CLEAN, TIP_B: CLEAN, TIP_C: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")


def when(**changes: object) -> dict[str, object]:
    """The arguments of `integrate`: `CENSUS` in `REPO` on `main` under prefix `m7`, `SUITE` as a list, no opt-out;
    `changes` applied."""
    arguments: dict[str, object] = {
        "stories": CENSUS, "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m7", "commands": list(SUITE),
        "allow_no_verification": False,
    }
    return arguments | changes


def story(status: str = "started") -> tuple:
    return ("record_story", StoryRun(card_id="integrate", title="Integrate", level=0, status=status, tip_branch=BRANCH))


def subtask(story_id: str) -> SubtaskRun:
    return SubtaskRun(card_id=story_id, branch=BRANCH, base_branch="main", status="started", worktree_path=WT)


def recorded(story_id: str) -> tuple:
    return ("record_subtask", "integrate", subtask(story_id))


def merge(tip: str) -> tuple:
    return ("merge_tip", REPO, WT, BRANCH, "main", tip)


def verify(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    return ("verify_suite", WT, commands, allow)


def walk(story_id: str, tip: str, files: Sequence[str]) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "integrate", subtask(story_id), REPO, SUITE, context, None, None)


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message)


ALL = [merge(TIP_C), merge(TIP_A), merge(TIP_B)]
BOTH = [merge(TIP_A), merge(TIP_B)]
RESOLVED_B = [*BOTH, story(), recorded(B_ID), walk(B_ID, TIP_B, CONFLICT.files)]


def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(merges=given.merges, verdict=given.verdict, journal=journal)
    service = IntegrationService(steps, FakeSubtaskWalker(given.ends, journal), FakeRunRecords(journal))
    try:
        outcome: object = service.integrate(**arguments)
    except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
        outcome = raised(type(error), str(error))
    return outcome, journal


ROWS = [
    pytest.param(Given(), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, verify()],
                 id="clean tips merge in level then census order and walk nothing"),
    pytest.param(Given(verdict=SuiteVerdict("failed", RED)), when(), IntegrateEscalation(None, (), FAILED), [*ALL, verify()],
                 id="a failing final verification escalates after the merges"),
    pytest.param(Given(verdict=SuiteVerdict("missing", MISSING)), when(commands=[]), IntegrateEscalation(None, (), MISSING),
                 [*ALL, verify(())], id="empty commands without the opt-out escalate after merging"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 [*ALL, verify((), True)], id="empty commands with the opt-out skip the final check"),
    pytest.param(Given(merges={TIP_A: HELD, TIP_B: HELD, TIP_C: HELD}), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 [*ALL, verify()], id="an already integrated milestone is a no-op"),
    pytest.param(Given(merges={TIP_C: CLEAN, TIP_A: WorkflowStepError(NO_TIP)}), when(), raised(WorkflowStepError, NO_TIP),
                 [merge(TIP_C), merge(TIP_A)], id="a missing story tip propagates the workflow's error"),
    pytest.param(Given(merges={TIP_C: UnfinishedMergeError(str(WT), UNFINISHED)}), when(),
                 IntegrateEscalation(C_ID, (), UNFINISHED), [merge(TIP_C)],
                 id="a merge already in progress escalates without walking"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE]), when(stories=PAIR),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), [*RESOLVED_B, verify(), story("done")],
                 id="a conflict is resolved under the integrate story"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "MERGE_HEAD exists")]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, CONFLICT.files, GAVE_UP), [*RESOLVED_B, story("escalated")],
                 id="a resolver that does not finish escalates and leaves the merge for a person"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("stopped", "verify", "stopped before verify")]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, CONFLICT.files, PARKED), [*RESOLVED_B, story("escalated")],
                 id="a stopped resolver walk escalates the same way"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT, TIP_C: CONFLICT_C}, ends=[DONE, DONE]),
                 when(stories=(A, B_FREE, C)), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID, C_ID), (B_ID, C_ID)),
                 [*RESOLVED_B, merge(TIP_C), recorded(C_ID), walk(C_ID, TIP_C, CONFLICT_C.files), verify(), story("done")],
                 id="two conflicting tips walk once each under one integrate story"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: HELD}), when(stories=PAIR), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
                 [*BOTH, verify()], id="a relaunch after a person finished the merge succeeds without walking"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE], verdict=SuiteVerdict("failed", RED)),
                 when(stories=PAIR), IntegrateEscalation(None, (), FAILED), [*RESOLVED_B, verify(), story("escalated")],
                 id="a failing final verification after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(merges={TIP_A: CONFLICT, TIP_B: UnfinishedMergeError(str(WT), UNFINISHED)}, ends=[DONE]),
                 when(stories=PAIR), IntegrateEscalation(B_ID, (), UNFINISHED),
                 [merge(TIP_A), story(), recorded(A_ID), walk(A_ID, TIP_A, CONFLICT.files), merge(TIP_B), story("escalated")],
                 id="a merge in progress after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[SubtaskWalkError("a journal write gave up")]),
                 when(stories=PAIR), raised(SubtaskWalkError, "a journal write gave up"), RESOLVED_B,
                 id="a subtask walk error propagates and leaves the story started"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), [],
                 id="a relative repository is refused before any port"),
    pytest.param(Given(), when(stories=(EMPTY,)), IntegrateSuccess(BRANCH, WT, (), ()), [verify()],
                 id="no story with a tip still verifies once and succeeds"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[CheckpointMismatchError("saved under another digest")]),
                 when(stories=PAIR), raised(CheckpointMismatchError, "saved under another digest"), RESOLVED_B,
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(), when(stories=iter(CENSUS)), IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, verify()],
                 id="a one-shot iterator of stories is read once"),
    pytest.param(Given(verdict=ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}")),
                 when(), raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 [*ALL, verify()], id="a refused final verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, journal", ROWS)
def test_integrate(given, when, then, journal):
    assert integrated(given, when) == (then, journal)


def test_a_second_integrate_on_the_same_service_records_the_integrate_story_again():
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, journal=journal)
    service = IntegrationService(steps, FakeSubtaskWalker([DONE, DONE], journal), FakeRunRecords(journal))
    first = service.integrate(**when(stories=PAIR))
    second = service.integrate(**when(stories=PAIR))
    one_pass = [*RESOLVED_B, verify(), story("done")]
    assert (first, second, journal) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        [*one_pass, *one_pass],
    )
```

Notes for the implementer:
- `when` is both a helper and the table's column name; the parameter shadows the helper inside `test_integrate` only,
  as in `test_bases_service.py`. Keep it.
- `story("started")` etc.: `StoryRun` coerces the `str` into its `Status`; equality is by value.
- The row `a one-shot iterator of stories is read once` holds one iterator built at collection time; it is consumed by
  that row only. Do not run the row twice in one session with `--count`-style plugins.
- If a line passes 140 characters, wrap it inside the brackets; do not shorten an id.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/modules/runs/application/services/test_integration_service.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.integration_service'`.

- [ ] **Step 3: Write minimal implementation**

Run `uv run xarch where unlit/modules/runs/application/services/integration_service.py` first. Create it:

```python
from collections.abc import Iterable, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.merged_base import resolver_context
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import UnfinishedMergeError
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, IntegrateEscalation, IntegrateSuccess


class IntegrationService:
    """Folds every story tip of a milestone into one integration branch through the workflow, handing a conflicting tip
    to the `integrate` resolver under the story `integrate`, and verifies the integrated branch once."""

    def __init__(self, steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records

    def integrate(
        self,
        stories: Iterable[StoryPlan],
        *,
        repo_dir: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> IntegrateSuccess | IntegrateEscalation:
        """Merge each story's tip into `<branch_prefix>-integrate`, in its worktree under `repo_dir`, in `merge_order`,
        then verify the branch once, and answer the outcome; a stop on the way is an `IntegrateEscalation`, never an
        exception.

        `repo_dir` relative raises `ValueError` before any step; `stories` is read once, and a story with no subtasks is
        left out. A merge already in progress in the worktree escalates naming its story, with the workflow's message,
        nothing walked. A conflicting tip is walked through the `integrate` resolver under the story `integrate`
        (recorded `started` once per call, before the first walk) and a subtask named for the conflicting story
        (recorded before each walk); a walk that does not end `done` escalates naming the story and the unmerged files.
        The suite is verified once after the last tip, even when nothing was merged; a `missing` or `failed` verdict
        escalates naming no story. Every escalation after the story `integrate` was recorded re-records it `escalated`
        first; a success re-records it `done`. Any other error a step raises propagates untouched, nothing walked after
        it. The base branch and the story branches are never written and nothing is pushed: every git write is
        `merge_tip`'s or the resolver's.
        """
        branch = integration_branch(branch_prefix)
        worktree = worktree_for(repo_dir, branch)
        suite = tuple(commands)
        recorded = False
        merged: list[str] = []
        resolved: list[str] = []
        for story, tip in merge_order(stories, branch_prefix, base_branch):
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, base_branch, tip)
            except UnfinishedMergeError as error:
                return self._escalate(IntegrateEscalation(story.id, (), str(error)), branch, recorded)
            if merge.conflict:
                if not recorded:
                    self._records.record_story(integrate_story(branch))
                    recorded = True
                subtask = integrate_subtask(story.id, branch, base_branch, worktree)
                self._records.record_subtask(INTEGRATE_STORY_ID, subtask)
                end = self._walker.walk_integrate(
                    story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                    extra_context=resolver_context(tip, merge.files, suite, allow_no_verification), stop=None,
                    resume_from=None,
                )
                if end.status != "done":
                    detail = integrate_resolver_detail(tip, branch, worktree, end)
                    return self._escalate(IntegrateEscalation(story.id, merge.files, detail), branch, recorded)
                resolved.append(story.id)
            merged.append(story.id)
        failure = final_verification_failure(worktree, self._steps.verify_suite(worktree, suite, allow_no_verification))
        if failure is not None:
            return self._escalate(IntegrateEscalation(None, (), failure), branch, recorded)
        if recorded:
            self._records.record_story(integrate_story(branch, "done"))
        return IntegrateSuccess(branch, worktree, tuple(merged), tuple(resolved))

    def _escalate(self, escalation: IntegrateEscalation, branch: str, recorded: bool) -> IntegrateEscalation:
        if recorded:
            self._records.record_story(integrate_story(branch, "escalated"))
        return escalation
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/modules/runs/application/services/test_integration_service.py -q`
Expected: PASS (21 passed: 20 rows of `test_integrate` and the reuse test).

If a row fails, read the assertion's diff of `(then, journal)`: the journal shows exactly which port call differs.
Fix the service, not the row, unless the row contradicts the spec's §2.

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all clean. If `xarch check --strict` reports a finding (for example a complexity or length rule on
`integrate`), follow its `fix:` line by moving a pure decision into `logic/milestone_integration.py` with a unit row,
never by loosening the profile.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/integration_service.py tests/modules/runs/application/services/test_integration_service.py
git commit -m "feat(runs): IntegrationService.integrate over WorkflowSteps, SubtaskWalker and RunRecords"
```

---

### Task 4: The test map of `am`'s `tests/test_integration.py`

**Files:**
- Create: `docs/project/engine-test-map/test_integration.md`

**Interfaces:**
- Consumes (Tasks 1-3): the test names `DI::test_the_integrate_story_and_phase_are_named_integrate`,
  `DI::test_each_outcome_keeps_its_fields_in_order_and_is_frozen`,
  `MI::test_the_integrate_story_is_level_0_on_the_integration_branch`,
  `MI::test_the_integrate_subtask_is_the_conflicting_story_on_the_integration_branch`,
  `MI::test_the_integrate_resolver_detail_is_whole`, `MI::test_final_verification_failure`, `IS::test_integrate`,
  `IS::test_a_second_integrate_on_the_same_service_records_the_integrate_story_again`; existing
  `IO::test_the_integration_branch_is_the_prefix_dash_integrate`,
  `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order`, `VS::test_verify_suite`.
- Produces: the map file; the meta-tests `tests/architecture/test_map_rows_name_real_tests.py` (every non-`left` row of
  a table with an "`unlit` test" column names tests that exist, aliases resolved from the `` `X` is `path` `` lines) and
  `tests/architecture/test_findings_name_their_closing.py` (every Findings entry's last sentence is a closing: `Closed
  by card `xxxxxxxx``, `Milestone 5…`, `Milestone 5, the maintainer's call.`, or `None, by design.`) read it.

- [ ] **Step 1: Confirm the meta-tests pass before the map exists (baseline)**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: PASS.

- [ ] **Step 2: Write the map**

Create `docs/project/engine-test-map/test_integration.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_integration.py`

Source: `am` at `74cc2a0`, `tests/test_integration.py` (13 tests), which tests `src/agent_manager/integration.py`. Card
`da5cbc72`.

Abbreviations: `IS` is `tests/modules/runs/application/services/test_integration_service.py`, `MI` is
`tests/modules/runs/application/logic/test_milestone_integration.py`, `DI` is `tests/modules/runs/domain/test_integration.py`,
`IO` is `tests/modules/runs/application/logic/test_integration_order.py`, `VS` is
`tests/modules/workflow/application/test_verify_suite.py`.

## Findings

1. No adapter carries `WorkflowSteps`, `SubtaskWalker` or `RunRecords` to `workflow`'s and `runstore`'s controllers
   ([test_bases.md](test_bases.md#findings) Finding 1, the import cycle of [test_runs.md](test_runs.md#findings)
   Finding 4); `IntegrationService` is reached only with fakes. Milestone 5, the maintainer's call.
2. Integrate over real git (the merge commits' order, the base and story branches untouched, `MERGE_HEAD` left in place,
   a person's commit kept on relaunch, the suite run in the integration worktree) is proved here as the calls integrate
   makes and the answers it reads. That git answers as scripted is proved by `workflow`'s `test_merge_tip` table and the
   `git`-tier `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`; end to end, by the
   replay. Milestone 5 (the replay, story S9).
3. That the Integrate story, its subtasks and the resolver's phases land in a real store and rebuild from events (`am`
   checked `rebuild_from_events` and a checkpoint) needs the adapters of Finding 1; the order of the calls is proved
   here (`IS::test_integrate`), the store's upsert by `runstore`, the walk by `workflow`. Milestone 5, the maintainer's
   call.
4. A story whose tip does not exist surfaces as the workflow's `WorkflowStepError` from the merge, after earlier tips
   were merged, where bases refuses up front with `ref_exists`; carried from `am` (spec D3). Milestone 5, the
   maintainer's call.
5. `integrate` takes no `store`, `run_id` or `runner_factory`: the walker and the records are bound to their run. None,
   by design.
6. `integration_branch` and `merge_order` were brought over earlier ([test_runs.md](test_runs.md#findings) Finding 8);
   their behaviour in this file's tests maps to `IO`. None, by design.

## Where each name went

| `am` name (`am:integration.py` line) | `unlit` place | Why |
|---|---|---|
| `PHASE` (38), `INTEGRATE_STORY_ID` (41), `INTEGRATE_STORY_TITLE` (44), `IntegrateSuccess` (48), `IntegrateEscalation` (60) | `unlit/modules/runs/domain/integration.py` (`PHASE` as `INTEGRATE_PHASE`) | values of the integration; the lists are tuples |
| `IntegrateOutcome` (70) | the return annotation of `IntegrationService.integrate` | no caller needs the alias |
| `integration_branch` (73), `merge_order` (78) | `unlit/modules/runs/application/logic/integration_order.py` | brought over earlier (Finding 6) |
| `_final_verification` (100) | `workflow`'s `VerifySuite` (the judgment, reached by `WorkflowSteps.verify_suite`) and `unlit/modules/runs/application/logic/milestone_integration.py` `final_verification_failure` (the text) | the suite runs in `workflow` |
| `_resolver_detail` (173) | `milestone_integration.integrate_resolver_detail` | every sentence is a rule |
| the story and subtask rows of `integrate_milestone` and `_resolve_conflict` | `milestone_integration.integrate_story`, `milestone_integration.integrate_subtask` | pure rows |
| `_resolve_conflict` (123), `integrate_milestone` (184) | `IntegrationService.integrate` (`unlit/modules/runs/application/services/integration_service.py`) over `WorkflowSteps.merge_tip`/`verify_suite`, `SubtaskWalker.walk_integrate`, `RunRecords` | the walk is `workflow`'s, the records `runstore`'s, each behind a port (Finding 1); no `run_id` (Finding 5) |
| the test file's `Repo`, `FakeResolver`, `FakeFactory`, `_FakeAdapter`, `_RecordingStore`, `_stub_walk`, `_cli_imports` | not brought over | the fakes of `tests/fakes/` stand for them |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_clean_tips_merge_in_level_then_census_order_and_dispatch_no_agent:375` | reshaped | `IS::test_integrate`, `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` | row `clean tips merge in level then census order and walk nothing` (Finding 2) |
| `test_a_failing_final_verification_escalates_after_the_merges:404` | reshaped | `IS::test_integrate`, `MI::test_final_verification_failure` | row `a failing final verification escalates after the merges` |
| `test_empty_commands_without_the_opt_out_escalate_after_merging:425` | reshaped | `IS::test_integrate`, `MI::test_final_verification_failure`, `VS::test_verify_suite` | row `empty commands without the opt-out escalate after merging`; the text is `VerifySuite`'s |
| `test_empty_commands_with_the_opt_out_skip_the_final_check:443` | reshaped | `IS::test_integrate` | row `empty commands with the opt-out skip the final check` |
| `test_an_already_integrated_milestone_is_a_no_op:459` | reshaped | `IS::test_integrate` | row `an already integrated milestone is a no-op` (Finding 2) |
| `test_a_missing_story_tip_propagates_the_git_error:483` | reshaped | `IS::test_integrate` | row `a missing story tip propagates the workflow's error` (Finding 4) |
| `test_a_merge_already_in_progress_escalates_without_dispatching:511` | reshaped | `IS::test_integrate` | row `a merge already in progress escalates without walking` (Finding 2) |
| `test_a_conflict_resolves_the_same_way_on_the_pygents_engine:551` | reshaped | `IS::test_integrate` | row `a conflict is resolved under the integrate story`; the engine angle is `workflow`'s (Finding 3) |
| `test_resolve_conflict_walks_integrate_with_the_same_arguments:633` | reshaped | `IS::test_integrate`, `MI::test_the_integrate_subtask_is_the_conflicting_story_on_the_integration_branch`, `MI::test_the_integrate_story_is_level_0_on_the_integration_branch` | row `a conflict is resolved under the integrate story`'s journal |
| `test_a_refusing_resolver_escalates_and_leaves_merge_head_in_place:683` | reshaped | `IS::test_integrate`, `MI::test_the_integrate_resolver_detail_is_whole` | rows `a resolver that does not finish escalates and leaves the merge for a person`, `a stopped resolver walk escalates the same way` (Finding 2) |
| `test_two_conflicting_tips_dispatch_once_each_under_one_integrate_story:714` | reshaped | `IS::test_integrate` | row `two conflicting tips walk once each under one integrate story` |
| `test_a_relaunch_after_a_human_finished_the_merge_succeeds_without_dispatch:747` | reshaped | `IS::test_integrate` | row `a relaunch after a person finished the merge succeeds without walking` (Finding 2) |
| `test_integration_source_never_imports_cli:806` | left | — | `runs/application/` may not import `cli/`, held by `xarch check --strict` |

## Added

| `unlit` test | what it adds |
|---|---|
| `IS::test_integrate` | row `a failing final verification after a resolved conflict re-records the integrate story escalated` |
| `IS::test_integrate` | row `a merge in progress after a resolved conflict re-records the integrate story escalated` |
| `IS::test_integrate` | row `a subtask walk error propagates and leaves the story started` |
| `IS::test_integrate` | row `a relative repository is refused before any port` |
| `IS::test_integrate` | row `no story with a tip still verifies once and succeeds` |
| `IS::test_integrate` | row `a checkpoint mismatch propagates` |
| `IS::test_integrate` | row `a one-shot iterator of stories is read once` |
| `IS::test_integrate` | row `a refused final verification propagates after the merges` |
| `IS::test_a_second_integrate_on_the_same_service_records_the_integrate_story_again` | "recorded in this call" is per call |
| `MI::test_the_integrate_resolver_detail_is_whole` | the resolver's text whole, for an escalated, a stopped and an empty end |
| `DI::test_the_integrate_story_and_phase_are_named_integrate` | the story's id and title and the escalation's phase |
| `DI::test_each_outcome_keeps_its_fields_in_order_and_is_frozen` | `IntegrateSuccess`, `IntegrateEscalation` |
````

Before saving, confirm the `am` line numbers of the "Where each name went" table against the pinned checkout
(`grep -n "^PHASE\|^INTEGRATE_\|^class Integrate\|^IntegrateOutcome\|^def " /home/mtts/Code/agent-manager-pin/src/agent_manager/integration.py`)
and correct any that differ; the numbers above are the `def`/`class`/assignment lines. Do not change the test-row line
numbers (they follow the spec).

- [ ] **Step 3: Run the meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: PASS. A failure names the file line and the reference or finding at fault: fix the map (a misspelt test
name, an alias not defined, a finding whose last sentence is not a closing), never the meta-test.

- [ ] **Step 4: Run every gate**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_integration.md
git commit -m "docs(test-map): am's test_integration.py, mapped to IntegrationService"
```

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| §2 step 1, relative `repo_dir` refused, no port | Task 3 row `a relative repository is refused before any port` |
| §2 step 2 merge loop in `merge_order`, no `ensure_worktree`/`ref_exists` | Task 3 rows 1, 5, 12; the journals contain only `merge_tip`/`verify_suite`/records/walks |
| §2 `UnfinishedMergeError` → escalation, re-record if recorded | Task 3 rows `a merge already in progress …`, `a merge in progress after a resolved conflict …` |
| §2 conflict: story once, subtask per tip, walk with `resolver_context`, `stop=None`, `resume_from=None` | Task 3 rows 8, 11; `walk()` helper |
| §2 walk not `done` (escalated, stopped) escalates with files and detail | Task 3 rows 9, 10; Task 2 resolver-detail table |
| §2 step 3 final verification once, three verdicts | Task 2 `test_final_verification_failure`; Task 3 rows 1-4, 13, 17 |
| §2 step 4 success, `done` re-record | Task 3 rows 8, 11 |
| "recorded in this call" per call | Task 3 reuse test |
| other errors propagate untouched, story left `started` | Task 3 rows 6, 15, 18, 20 |
| §3.1 domain values and constants | Task 1 |
| §3.2 four rules, `resolver_context` imported not copied | Task 2; Task 3 imports `resolver_context` from `merged_base` |
| §3.3 service, no `Path.resolve`, no `#` comment | Task 3 code |
| §4 D1-D4 | Task 3 (values returned; `stop=None, resume_from=None`; no `ref_exists`; verdict mapped only) |
| §6 test table rows 1-17 | Task 3 rows, ids in spec order, then the Review Focus rows |
| §7 test map, findings with closings, names, tests, added | Task 4 |
| §8 out of scope | no port, fake, adapter, controller, `workflow` or README change in any task |

The plan's code was dry-run by the planner (every file of Tasks 1-4 written as given, then removed): the three new test
files gave 35 passed (4 + 10 + 21), and `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` were
all green with them in place.
<!-- task-pipeline: validated -->
