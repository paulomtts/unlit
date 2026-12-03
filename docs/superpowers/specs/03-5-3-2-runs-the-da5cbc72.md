# 03.5.3.2 runs: the milestone's integration — design spec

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

## 1. What this card delivers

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

## 2. Behaviour of `IntegrationService.integrate`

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

## 3. Parts and their contracts

Placement was checked with `uv run xarch where`; the planner re-runs it for every file before creating it.

### 3.1 `runs` domain (unit tier)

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

### 3.2 `runs` pure rules (unit tier)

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

### 3.3 `runs` service (integration tier)

`unlit/modules/runs/application/services/integration_service.py`: `IntegrationService` as in §2. Its class and method
docstrings state the contract of §2 (what a caller can rely on), not `am`. No `Path.resolve` (the profile forbids it in
services). `am`'s one `#` comment (l. 226-228, why an unfinished merge is escalated untouched) becomes a docstring sentence or is dropped (`no-comments` guard).

## 4. Decisions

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

## 5. Identity wording

None of `integration.py`'s texts names `am`, `brd` or `AM_`; they are carried verbatim.

## 6. Tests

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

## 7. The test map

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

## 8. Out of scope

- Every adapter over another module's controller (Finding 1).
- Wiring integrate into the milestone run, the run's status from the outcome, the board comment of an escalation
  (`orchestrate.py`; S5/S6 cards).
- A controller use case or contract type for integrate (S6/S8).
- Any change to `merge_order`, `integration_branch`, `BasesService`, the ports or the fakes, or to `workflow`.
- `tests/scenario/` (frozen) and the replay of the `integrate_*` scenarios (S9).
