# 03.5.3.1 runs: merged bases Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `BasesService.build` builds a multi-blocker story's merged base branch through three `runs` ports (proved with
fakes), and `workflow` gains the `VerifySuite` use case the later `WorkflowSteps` adapter will send.

**Architecture:** Values and errors in `runs/domain/`, every sentence and pure decision in
`runs/application/logic/merged_base.py`, the sequence in `runs/application/services/bases_service.py` over the ports
`WorkflowSteps` (extended), `SubtaskWalker` and `RunRecords` (new). No adapter is built (spec §1.1). `workflow` gets a
command, five result variants, a `SuiteVerdictService` and a controller method.

**Tech Stack:** Python 3.13, pytest, pydantic (only for the existing `StoryRun`/`SubtaskRun` models), `uv`, `ruff`,
`xarch`.

**Spec:** `docs/superpowers/specs/03-5-3-1-runs-merged-b97774ca.md` (reproduced verbatim below, under "The spec").

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); the `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only: no history, no implementation notes, no comparison with `am`.
- `tests/scenario/` is frozen; the `am` pin (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read, never
  edited.
- Never loosen the profile, a guard, a gate or an existing test. The old `run_git` tests of
  `tests/modules/runs/application/ports/test_workflow_steps.py` stay byte-for-byte.
- No adapter over another module's controller; no `RecordStory` in `runstore`; no test in the `git` tier (spec §1.1).
- `build` is synchronous; no `run_id` parameter (D1, D2).
- Every `am` text is carried verbatim (spec §2, §5); `docs/project/engine-deviations.md` is not edited.
- A port lands in the same commit as its first user (`xarch` reports an unnamed port as `dead-code`): `SubtaskWalker`
  and `RunRecords` land with `BasesService` in Task 3.
- Line length is 140 (`ruff.toml`). Imports sorted (`ruff` rule `I`): `tests.*` before `unlit.*`.
- Before creating any file, run `uv run xarch where <path>`; the placement of every file below was checked with it.
- `TipMerge`'s fields are declared in the order `conflict`, `already_merged`, `files` (the spec lists the same three
  fields, no order). The spec's order `conflict`, `files`, `already_merged` is an in-order subset of `workflow`'s
  `TipMerged` (`created, conflict, files, merged, already_merged, detail`), and `xarch check --strict` refuses it as
  `no-twins` (`min_subset: 3`); verified by running it. Build `TipMerge` by keyword where a test can; the one
  positional use is `test_steps.py`, which follows this order.

## Review Focus

1. A resume whose `MERGE_HEAD` is set but a later tip names no commit (`resolve_ref` answers `None` for
   `<tip>^{commit}`): a person expects a `WorkflowStepError` naming the tip and the worktree, nothing walked, nothing
   recorded. Pinned by `test_build` row `a resumed tip that names no commit is a workflow step error` (Task 3).
2. A resume followed by a fresh conflict on a later tip: the `bases` story must be recorded once, the subtask again
   before the second walk. Pinned by row `a conflict after a resume records the story once` (Task 3).
3. `ensure_worktree` failing (a busy lock, a git failure): the error propagates and nothing is merged or verified.
   Pinned by row `a failed ensure propagates and merges nothing` (Task 3).
4. A resumed resolver that is stopped again: the base is parked (`stopped=True`) under the generic label, and nothing
   is merged. Pinned by row `a stopped resumed resolver parks the base under the generic label` (Task 3).
5. `verify_suite` refusing its input (`ValueError`) after the merges: the refusal propagates untouched and no result is
   returned. Pinned by row `a refused verification propagates after the merges` (Task 3). Also, every `test_build` row
   passes `commands` as a `list` and the journal expects a `tuple`, so the conversion is pinned everywhere.

---

## The spec (verbatim, headings nested under this section)

### 03.5.3.1 runs: merged bases — design spec

Card `b97774ca` (story S3 "Bases and integration", `1c61cb95`). Source: `am` at `74cc2a0`,
`src/agent_manager/bases.py` (392 lines) and `tests/test_bases.py` (38 test functions).

Parent designs, which bind this card:

- Milestone 5 spec, `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` ("M5"): §3 l. 54-91 (where
  the code goes, the ports `RunRecords`, `SubtaskWalker`, `WorkflowSteps` l. 64-70, a port lands with its first user
  l. 79-80, one service for the bases l. 81-84, services tested directly before S8 l. 195-197), §4 l. 95-97 (the engine
  speaks as `unlit`), §6 l. 124-135 (how the tests come over), §10 Call 2 l. 210-211 (`runs` reaches git only through
  `workflow`).
- Phase design, `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` ("P3"): §5 l. 112-119 (identity
  wording), §6 l. 135-162 (modules reached through an adapter of their own; a split moves code, never changes what it
  does), §7 l. 177-199 (tests reshaped to the repository's rules, the test map, findings).

#### 1. What this card delivers

A sequence, `BasesService.build`, that builds a multi-blocker story's merged base branch, exactly as `am`'s
`bases.build` does: cut the base from the first blocker tip, merge every other tip into it, hand a conflicting tip to the
`integrate` workflow, verify the result once, and report what it merged. It is reached through three ports of `runs`
(`WorkflowSteps`, extended; `SubtaskWalker` and `RunRecords`, new) and proved with fakes of them. `workflow` gains one
use case, `verify_suite`, that the later adapter of `WorkflowSteps` will call (M5 §3 l. 68-70).

##### 1.1 What this card cannot deliver, and why (read before planning)

`runs` adapters over `workflow`'s or `runstore`'s controller cannot be built. A probe adapter in
`unlit/modules/runs/adapters/` that imports `unlit.modules.workflow.contract` makes `uv run xarch check --strict` report
the import cycle `harness, runs, runstore, workflow` (`runstore`'s adapters import `runs.contract` for the run records;
`workflow`'s adapter `runstore_journal.py` imports `runstore.contract`). This is the open Finding 4 of
`docs/project/engine-test-map/test_runs.md` ("Milestone 5, the maintainer's call"). The card's rules say: if the guard
blocks the work, stop and say so; do not work around it.

So this card builds **no adapter**. Concretely:

- No `WorkflowModuleSteps`, no `WorkflowSubtaskWalker`, no `RunstoreRunRecords` adapter, and no `RecordStory` use case
  in `runstore`'s contract (it would have no caller until the `RunRecords` adapter exists).
- No test in the `git` tier. The `git` tier tests an adapter that drives git (`docs/project/testing.md` §3.4, §5.1);
  `runs` has none. The real-git behaviour `bases` relies on is already proved by `workflow`'s controller tables and its
  `GitCli` git-tier tables (cited row by row in the test map); `bases` over real git end to end is proved by the replay
  (M5 §7). Both gaps are written as findings (section 7).

Everything else in the card is buildable and is in scope.

#### 2. Behaviour of `BasesService.build`

`BasesService(steps: WorkflowSteps, walker: SubtaskWalker | None = None, records: RunRecords | None = None)`.

`build(root: RootPlan, tips: Sequence[str], *, repo_dir: Path, commands: Sequence[str], allow_no_verification: bool,
story_id: str | None, stop: StopSignal | None, resume_from: object | None = None) -> BaseResult`

`RootPlan` is `unlit/modules/runs/domain/stack.py`; `StopSignal` is `unlit/kernel/stop.py`. Only `root.branch` is read.
`build` is synchronous (section 4, D1). Call it `branch` below; `worktree` is `worktree_for(repo_dir, branch)`
(`application/logic/worktree_path.py`).

"A resolver is available" means `walker`, `records` and `story_id` are all not `None` (`am`: `store`,
`story_id`, `runner_factory`, l. 301, 346).

Steps, in this order; each observable as the order of the port calls:

1. `tips` empty: raise `ValueError("bases.build needs at least one blocker tip to build {branch}, got none")`. No port
   is called.
2. `repo_dir` relative: `worktree_for` raises `ValueError`; no port is called.
3. Every tip, in order, is asked with `steps.ref_exists(repo_dir, tip)`. If any is absent, raise
   `BaseFailed("cannot build the merged base {branch}: blocker tip {missing, joined by ', '} does not exist in
   {repo_dir}")`, `stopped=False`. Nothing is cut: `ensure_worktree` is not called.
4. `steps.ensure_worktree(branch, tips[0], worktree, repo_dir)` (no fast-forward). An existing branch or worktree is
   reused; that is the workflow's (`EnsureWorktree`).
5. **Resume** (only when `resume_from is not None`):
   1. No resolver available: raise `BaseFailed("cannot continue the resolver of the merged base {branch}: continuing it
      needs a store, a story id and a runner factory; the worktree is left as it is in {worktree}")`. The words are
      `am`'s, kept (Finding 6).
   2. The resumed tip: `head = steps.resolve_ref(worktree, "MERGE_HEAD")`. `None` means no merge in progress, so no
      resumed tip. Otherwise, for each tip of `tips[1:]` in order, `steps.resolve_ref(worktree, f"{tip}^{{commit}}")`;
      the first equal to `head` is the resumed tip; none equal means no resumed tip. A tip whose lookup answers `None`
      raises `WorkflowStepError("{tip} does not name a commit in {worktree}")` (`am` raised `GitError` from the same
      command, l. 126).
   3. `label` is the resumed tip, or the text `the tip it was resolving` when there is none.
   4. `records.record_story(bases_story())`, then the resolver walk (step 7) for `label`, `files=()`, with
      `resume_from`.
   5. The walk's end is judged (step 8); a failure is raised. When there is a resumed tip it is appended to `resolved`.
6. **Merge loop**, for each `tip` of `tips[1:]` in order: `steps.merge_tip(repo_dir, worktree, branch, tips[0], tip)`.
   - `UnfinishedMergeError` raised by the port: raise `BaseFailed("cannot build the merged base {branch}: {the error's
     message}")`, `stopped=False`, chained from it. The message is `workflow`'s: it says the earlier conflict "was never
     resolved" and names the worktree.
   - A conflict (`TipMerge.conflict`): with no resolver available, raise `BaseFailed("conflict merging {tip} into the
     merged base {branch} ({files, joined by ', '}): no resolver is available, so the merge is left in progress in
     {worktree} for a human")`; nothing is recorded and nothing walks. Otherwise, the first conflict of this `build`
     (and not after a resume already recorded it) calls `records.record_story(bases_story())`; then the resolver walk
     (step 7) for `tip` and the conflict's `files`; its end is judged (step 8); on `done`, `tip` is appended to
     `resolved`.
   - Then the tip is classified: `already_merged` when `TipMerge.already_merged` and the tip is not in `resolved`,
     else `merged`. (A tip the resumed resolver finished is reported `merged`, as `am` l. 374-379.)
7. **The resolver walk** for one tip: `records.record_subtask("bases", SubtaskRun(card_id=resolver_card_id(story_id),
   branch=branch, base_branch=tips[0], status="started", worktree_path=worktree))`, then
   `walker.walk_integrate(story_id="bases", subtask=<that subtask>, repo_dir=repo_dir, commands=tuple(commands),
   extra_context=resolver_context(tip, files, commands, allow_no_verification), stop=stop, resume_from=<build's
   resume_from in step 5, None in the merge loop>)`. `resolver_context` is `{"merge_tip": tip, "conflict_files": list(files), **gate_context(commands,
   allow_no_verification)}` (`am` l. 202-206; `gate_context` is `application/logic/gate_context.py`). The subtask is
   recorded before the walk, every walk (`am` l. 191).
8. **Judging a walk's end** (`WalkEnd`): `stopped` raises `BaseFailed(stopped_detail, stopped=True)`; any status other
   than `done` raises `BaseFailed(resolver_detail)`; `done` passes. Texts, `am` l. 213-233, verbatim:
   - `resolver_detail`: `"the resolver did not finish merging {tip} into the merged base {branch}: phase
     {failed_phase!r} ended {status} ({detail}). The branch and worktree are left as they are in {worktree}; a human
     must finish the merge there, then relaunch."`
   - `stopped_detail`: `"the resolver merging {tip} into the merged base {branch} was stopped ({detail}). The branch and
     worktree are left as they are in {worktree}, with a parked checkpoint to continue from."`
9. **Verify once**: `steps.verify_suite(worktree, tuple(commands), allow_no_verification)`. `missing` raises
   `BaseFailed("the merged base {branch} has no verification: {detail}")`; `failed` raises `BaseFailed("the merged base
   {branch} failed its verification in {worktree}: {detail}")`; `verified` passes. Verification runs after a resolved
   conflict too (the resolver's own `verify` phase is separate).
10. Return `BaseResult(branch, merged, already_merged, resolved)`.

Errors other than `BaseFailed` that a port raises (`ValueError` for a refused input, `WorkflowStepError`,
`SubtaskWalkError`, `CheckpointMismatchError`) propagate untouched, as `am`'s `GitError`, `ValueError`,
`RepositoryLockTimeoutError`, `VerifyError`, `EngineError`, `CheckpointMismatch` and `JournalBusy` did. Nothing is
pushed; the milestone's base branch is never checked out, merged into or moved (every git write is the workflow's
`ensure_worktree` or `merge_tip`).

#### 3. Parts and their contracts

Placement was checked with `uv run xarch where`; the planner re-runs it for every file before creating it.

##### 3.1 `runs` domain (unit tier)

- `unlit/modules/runs/domain/bases.py`: `BASES_STORY_ID = "bases"`, `BASES_STORY_TITLE = "Merged bases"`, and
  `BaseResult` (frozen dataclass, fields in this order: `branch: str`, `merged: tuple[str, ...]`, `already_merged:
  tuple[str, ...]`, `resolved: tuple[str, ...]`; `resolved` tips are in `merged` too). Test:
  `tests/modules/runs/domain/test_bases.py`.
- `unlit/modules/runs/domain/steps.py`: what the workflow answers `runs`, as `runs` values:
  - `TipMerge` (frozen): `conflict: bool`, `files: tuple[str, ...]` (unmerged files, git's order), `already_merged:
    bool`.
  - `SuiteVerdict` (frozen): `kind: Literal["verified", "missing", "failed"]`, `detail: str = ""`.
  - `WalkEnd` (frozen): `status: Literal["done", "escalated", "stopped"]`, `failed_phase: str | None = None`, `detail:
    str | None = None`.
  Test: `tests/modules/runs/domain/test_steps.py`.
- `unlit/modules/runs/domain/errors.py` gains:
  - `BaseFailed(Exception)`: `BaseFailed(detail, *, stopped=False)`; `.detail`, `.stopped`, `str()` is `detail`.
  - `WorkflowStepError(RuntimeError)`: a workflow step failed (git failed, the repository's lock wait ran out, a
    verification command could not start); its message is the workflow's.
  - `UnfinishedMergeError(RuntimeError)`: `UnfinishedMergeError(worktree: str, message: str)`; `.worktree`; `str()` is
    `message`.
  - `SubtaskWalkError(RuntimeError)`: the workflow refused a walk or a journal write gave up; its message is the
    workflow's.
  Tests: `tests/modules/runs/domain/test_errors.py`.

##### 3.2 `runs` pure rules (unit tier)

`unlit/modules/runs/application/logic/merged_base.py` (test `tests/modules/runs/application/logic/test_merged_base.py`):
`resolver_card_id(story_id) -> "base-<story_id>"`; `bases_story() -> StoryRun(card_id="bases", title="Merged bases",
level=0, status="started")`; `resolver_context(tip, files, commands, allow_no_verification)`; the texts of section 2
(`missing_tips_detail`, `no_resolver_detail`, `no_resume_resolver_detail`, `unfinished_merge_detail`); `walk_failure(tip,
branch, worktree, end: WalkEnd) -> BaseFailed | None`; `verdict_failure(branch, worktree, verdict: SuiteVerdict) ->
BaseFailed | None`; `is_already_merged(merge: TipMerge, tip, resolved) -> bool`. Every text is pinned whole in a table
row.

##### 3.3 `runs` ports (integration tier, each proved against its fake)

- `WorkflowSteps` (`application/ports/workflow_steps.py`) keeps `run_git` unchanged and gains:
  - `ref_exists(repo: Path, ref: str) -> bool`: whether `rev-parse --verify --quiet <ref>` resolves (to be carried by
    `CheckRef`, as the README's milestone-5 workflow list already plans). Raises `ValueError` (the workflow's refusal)
    for a relative `repo` or blank `ref`; `WorkflowStepError` for any other git failure, never read as absent.
  - `resolve_ref(repo: Path, ref: str) -> str | None`: the sha `rev-parse --verify --quiet <ref>` prints, stripped;
    `None` when git exits 1; `WorkflowStepError` for any other failure; `ValueError` for a refused input (to be carried
    by `RunGit`, whose `GitFailed.exit_code` tells exit 1 apart).
  - `ensure_worktree(branch: str, base: str, worktree: Path, repo_dir: Path) -> None` (by `EnsureWorktree`,
    `fast_forward=False`). `ValueError` for a refused input, `WorkflowStepError` for a git failure or a busy lock.
  - `merge_tip(repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge` (by
    `MergeTip`). A conflict is a `TipMerge` with `conflict=True`, left in progress. `UnfinishedMergeError` when a merge
    was already in progress (nothing ran); `ValueError` for a refused input; `WorkflowStepError` for a git failure or a
    busy lock.
  - `verify_suite(worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict` (by
    `workflow`'s new `VerifySuite`, 3.5). `ValueError` for a refused input; `WorkflowStepError` when a command cannot
    start.
- `SubtaskWalker` (new, `application/ports/subtask_walker.py`): a walker is bound to one run (its id, folder and agent
  settings) by whoever builds it.
  - `walk_integrate(*, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...], extra_context:
    Mapping[str, object], stop: StopSignal | None, resume_from: object | None) -> WalkEnd`: walk `subtask` through the
    `integrate` workflow to an end. `resume_from` is a saved checkpoint as the run's records hand it back, passed through
    untouched. Raises `CheckpointMismatchError` (existing, `domain/errors.py`) when the checkpoint was saved under
    another digest, nothing run; `SubtaskWalkError` when the workflow refused the walk or a journal write gave up.
- `RunRecords` (new, `application/ports/run_records.py`), the first two of the writes M5 §3 l. 64-66 lists:
  - `record_story(story: StoryRun) -> None`: insert or update the story's row in the run.
  - `record_subtask(story_id: str, subtask: SubtaskRun) -> None`: insert or update the subtask's row under that story.

##### 3.4 Fakes (`tests/fakes/`)

All fakes follow `tests/fakes/fake_workflow_steps.py`: an unscripted call raises `LookupError`, a bug of the test.

- `FakeWorkflowSteps` keeps its constructor's first argument, `answers`, and `calls` for `run_git`, byte-for-byte
  compatible with today's tests. New keyword-only scripts: `refs: Mapping[str, bool]` (by ref), `resolved:
  Mapping[str, str | None | Exception]` (by ref), `ensured: Exception | None = None` (raised when set), `merges:
  Mapping[str, TipMerge | Exception]` (by tip), `verdict: SuiteVerdict | Exception = SuiteVerdict("verified")`, and
  `journal: list | None` (shared, like `FakeRepositoryLock(journal=...)`). Each new method appends one tuple to
  `journal` before answering: `("ref_exists", repo, ref)`, `("resolve_ref", repo, ref)`, `("ensure_worktree", branch,
  base, worktree, repo_dir)`, `("merge_tip", repo_dir, worktree, integration_branch, base_branch, tip)`,
  `("verify_suite", worktree, commands, allow_no_verification)`.
- `FakeSubtaskWalker(ends: Sequence[WalkEnd | Exception], journal: list | None = None)`: answers the next scripted end
  per call, appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop,
  resume_from)`; more calls than ends raise `LookupError`.
- `FakeRunRecords(journal: list | None = None)`: appends `("record_story", story)` and `("record_subtask", story_id,
  subtask)`. (It is a fake, not a `Mock(spec=...)`, because the service test reads the order of records and walks back
  from one shared journal.)

##### 3.5 `workflow`: the `verify_suite` use case (integration tier)

A small addition to `workflow`'s contract and controller (the card's rule for a missing use case), so the later
`WorkflowSteps` adapter has something to send and `integration` (card `da5cbc72`, `am`'s `_final_verification`) can reuse
it.

- Command `VerifySuite(worktree: Path, commands: tuple[str, ...], allow_no_verification: bool)` in
  `workflow/contract/commands.py`.
- Results in `workflow/contract/results.py`: `SuiteVerified()`, `SuiteMissing(detail: str)`, `SuiteFailed(detail:
  str)`, `SuiteUnrunnable(message: str)`, and the existing `StepRefused(message)`;
  `VerifySuiteResult = SuiteVerified | SuiteMissing | SuiteFailed | SuiteUnrunnable | StepRefused`. All exported from
  `workflow/contract/__init__.py`.
- `WorkflowController.verify_suite(cmd) -> VerifySuiteResult`, over a new service (suggested
  `application/services/suite_verdict_service.py`, `SuiteVerdictService.judge`) that composes what exists:
  1. `verification_gate(list(commands), bool(allow_no_verification), True)` (`application/logic/gates.py`, the
     caller-provided wording, as `am`'s `bases._verify` and `integration._final_verification` pass `True`): a blocked
     verdict is `SuiteMissing(detail)`; no command runs.
  2. No commands (and allowed): `SuiteVerified()`; no command runs.
  3. Else `VerifyService.run_suite(list(commands), worktree)` (no log folder, no ids, no Explore commands), judged by
     `verification_passed_gate`: `None` is `SuiteVerified()`, a blocked verdict is `SuiteFailed(detail)`.
  4. `ValueError` from `run_suite` (a worktree that is not an existing absolute folder, malformed commands):
     `StepRefused(str(error))`. `VerifyError` (a command could not start): `SuiteUnrunnable(str(error))`.
- The controller's constructor gains the service as a keyword argument; its two builders in tests
  (`tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/walk_rig.py`) pass it. Nothing in
  `unlit/bootstrap/` builds `WorkflowController` yet (S8).

#### 4. Decisions

- **D1 `build` is synchronous.** `am`'s `build` was a coroutine that sent each git and verify call to a thread
  (`asyncio.to_thread`) and awaited the resolver on the loop. `unlit`'s `WorkflowController.walk_subtask` is
  synchronous and `runs/application/` holds no event loop (M5 §3 l. 76-78: `grafo` and the lanes are adapters). The
  merged-base lane (card 03.5.5.2, `06229e10`) runs `build` off the loop. Nothing a caller of the lane sees changes;
  not a deviation. The two `am` tests on threads are `left` for that card.
- **D2 No `run_id`.** The walker is bound to one run, so `am`'s `run_id` parameter and its fallback to the store's id
  (l. 322, 366) have no counterpart. `None, by design` (Finding 5).
- **D3 Errors, not results, from the ports.** The ports raise `runs` domain errors where `am` raised; `BaseFailed`
  stays an exception. The workflow's result variants map one to one: `StepRefused` → `ValueError`, `GitFailed` and
  `RepositoryBusy` and `SuiteUnrunnable` → `WorkflowStepError`, `MergeInProgress` → `UnfinishedMergeError`,
  `WalkRefused` and `WalkBusy` → `SubtaskWalkError`, `CheckpointMismatched` → `CheckpointMismatchError`. The adapters
  that perform this mapping are out of scope (1.1); the ports' docstrings state it.
- **D4 The worktree is not checked for existence before reading `MERGE_HEAD`.** `am`'s `_in_progress_tip` returned
  `None` for a missing worktree (l. 115-116), but it is only called after `ensure` made the worktree, so the branch
  never ran; reading the file system from a service would need a port for nothing.
- **No deviation.** No obvious defect was found that is fixable here; `docs/project/engine-deviations.md` is not
  edited.

#### 5. Identity wording

None of `bases.py`'s texts names `am`, `brd` or `AM_`; they are carried verbatim. Docstrings state contracts only; the
two `#` comments of `am` (l. 339-340, 374-375) become docstring sentences or are dropped (`no-comments` guard).

#### 6. Tests

Tier is decided by the folder (`docs/project/testing.md` §1, §3). No test reaches a private name; no test asserts on
the wall clock; nothing skipped.

| Test file | Tier | Why this tier | What it proves |
|---|---|---|---|
| `tests/modules/runs/domain/test_bases.py` | unit | a domain value | `BaseResult`'s fields in order and frozen; `BASES_STORY_ID`, `BASES_STORY_TITLE` |
| `tests/modules/runs/domain/test_steps.py` | unit | domain values | `TipMerge`, `SuiteVerdict` (default detail `""`), `WalkEnd` (defaults `None`), each frozen |
| `tests/modules/runs/domain/test_errors.py` (add) | unit | domain errors | `BaseFailed` detail/stopped/str and default `stopped=False`; `UnfinishedMergeError` keeps `worktree` and message; `WorkflowStepError`, `SubtaskWalkError` are `RuntimeError`s with the given message |
| `tests/modules/runs/application/logic/test_merged_base.py` | unit | pure rules | `resolver_card_id`; `bases_story`; `resolver_context` key order and values (with and without the opt-out); each detail text whole; `walk_failure` rows `done`→`None`, `escalated`→failure, `stopped`→`stopped=True`; `verdict_failure` rows for the three kinds; `is_already_merged` rows (already merged and not resolved / resolved / not already merged) |
| `tests/modules/runs/application/ports/test_workflow_steps.py` (extend) | integration | a port proved against its fake | each new method answers its script, raises a scripted exception, journals its call; an unscripted ref/tip raises `LookupError`; the old `run_git` tests unchanged |
| `tests/modules/runs/application/ports/test_subtask_walker.py` | integration | same | ends answered in order, exceptions raised, calls journalled, an extra call is `LookupError` |
| `tests/modules/runs/application/ports/test_run_records.py` | integration | same | both writes journalled in order into a shared journal |
| `tests/modules/runs/application/services/test_bases_service.py` | integration | the service's use case, driven directly (M5 l. 195-197; the `runs` controller is empty until S8) | one table `test_build` with `given` (the three fakes' scripts and whether `walker`/`records`/`story_id` are given), `when` (the `build` arguments), `then` (the `BaseResult`, or the raised error's class, `detail`/message and `stopped`), and `journal` (the exact ordered port calls); rows listed below |
| `tests/modules/workflow/application/test_verify_suite.py` | integration | a `workflow` use case through its controller | one row per `VerifySuiteResult` variant, below |

Rows of `test_build` (ids are the outcome sentences; the planner may shorten them, keeping one per line):

1. two clean tips merge into the base (`merged=("m7/b",)`; journal: two `ref_exists`, `ensure_worktree` from `m7/a`,
   one `merge_tip`, `verify_suite` in the base worktree).
2. a tip the base already holds is already merged (relaunch: nothing re-merged, nothing walked).
3. a later tip inside the first is already merged (tips `m7/b`, `m7/a`).
4. a tip given as a sha is reported as given.
5. a missing later tip fails naming it before anything is cut; 6. a missing first tip, same; 7. two missing tips are
   both named, comma-joined.
8. no tips is refused before any port is called (`ValueError`).
9. a relative repository is refused before any port is called (`ValueError`).
10. a conflict is resolved by the integrate resolver (journal: `record_story(bases_story())`, `record_subtask("bases",
    started subtask with card `base-<story>`, branch, base `m7/a`, the worktree)`, `walk_integrate` with story
    `bases`, `extra_context` `{merge_tip, conflict_files, suite_cmds, allow_no_verification, caller_provided,
    provided_verification}`, the `stop` given; then `verify_suite`); result `merged == resolved == ("m7/b",)`.
11. a clean build records nothing and walks nothing, even with a resolver available.
12. two conflicts in one base are each resolved under the same card, the story recorded once, the subtask before each
    walk.
13. a conflict without a walker fails for a human (detail names the tip, the files, the worktree; no record, no walk).
14. a conflict without records fails for a human; 15. a conflict without a story id fails for a human.
16. a resolver that escalates fails the base (`resolver_detail` whole, `stopped=False`), no verify after it.
17. a stopped resolver parks the base (`stopped_detail` whole, `stopped=True`).
18. an unfinished merge fails for a human (`UnfinishedMergeError` → `BaseFailed` naming "never resolved" and the
    worktree; nothing walked).
19. an escalation at the resolver's verify phase fails the base (`WalkEnd("escalated", "verify", ...)`).
20. a missing suite fails the base (`SuiteVerdict("missing", d)` → `has no verification: d`).
21. an empty suite allowed to skip builds the base (`verify_suite` called with `()` and `True`).
22. a failing suite fails the base naming the worktree.
23. a resumed resolver parked after its merge continues and the tip counts as already merged (`MERGE_HEAD` absent →
    label `the tip it was resolving`; walk with `resume_from` and `files=[]`; `merge_tip` answers already merged;
    `resolved == ()`).
24. a resumed resolver mid-merge finishes it and the tip counts merged and resolved (`MERGE_HEAD` equals `m7/b^{commit}`).
25. a resume with no resolver available fails for a human, after `ensure_worktree` and before any merge.
26. a resume whose `MERGE_HEAD` names none of the tips walks under the generic label.
27. a port's `WorkflowStepError` propagates untouched (raised by `merge_tip`).
28. a walker's `SubtaskWalkError` propagates untouched; 29. a walker's `CheckpointMismatchError` propagates untouched.

Rows of `test_verify_suite` (fakes: `FakeCommandRunner`, existing suite-log fake):
a green suite is verified; a red command fails with run_suite's detail; an empty suite not allowed is missing with the
gate's caller-provided detail and runs nothing; an empty suite allowed is verified and runs nothing; a command that
cannot start is unrunnable naming it; a worktree that is not an existing absolute folder is refused.

#### 7. The test map

Create `docs/project/engine-test-map/test_bases.md` in the layout of `README.md` (Source line naming card `b97774ca`;
Abbreviations; `## Findings`; `## Where each name went`; `## Tests` with one row for each of the 38 `am` tests, line
numbers in the `:NNN` style; `## Added` for the new tests with no `am` test behind them, including every
`test_verify_suite` row and the new port tests). Every non-`left` row names a test that exists; every Findings entry
ends with its closing (the meta-tests enforce both). `README.md`'s milestone-5 counts table is S10's (card `8e08ce72`),
not this card's. Add one line to the README's milestone-5 workflow list (l. ~1297) naming `VerifySuite` for `bases.py`
l. 132 `_verify` and `integration.py` l. 100 `_final_verification`.

Verdicts (abbreviations: `BS` the service test, `MB` the logic test, `D` the domain tests):

| `am` test | verdict | `unlit` |
|---|---|---|
| `test_the_result_and_failure_shapes_are_the_plans:177` | reshaped | `D` `test_bases.py`, `test_errors.py` |
| `test_build_is_a_plain_coroutine_that_does_not_import_grafo:193` | left | D1: synchronous; `grafo` held out of `application/` by `xarch check --strict`; card 03.5.5.2 |
| `test_two_clean_tips_merge_into_the_base:220` | reshaped | `BS` row 1 (Finding 2) |
| `test_building_twice_merges_nothing_the_second_time:239` | reshaped | `BS` row 2 |
| `test_a_tip_already_inside_the_other_is_already_merged:256` | reshaped | `BS` row 3 |
| `test_a_removed_base_worktree_is_re_added_and_nothing_is_re_merged:273` | reshaped | `BS` row 2 (ensure asked every build); the re-add is `workflow`'s ensure rows (Finding 2) |
| `test_an_rm_rf_base_worktree_is_re_added_and_nothing_is_re_merged:291` | reshaped | same (Finding 2) |
| `test_a_tip_given_as_a_sha_is_merged_and_reported_as_given:317` | reshaped | `BS` row 4 |
| `test_a_missing_tip_fails_naming_the_ref:512` | reshaped | `BS` rows 5, 6 |
| `test_no_tips_is_refused_before_any_git:531` | reshaped | `BS` row 8 |
| `test_a_conflict_is_resolved_by_the_integrate_resolver:543` | reshaped | `BS` row 10 (Finding 2) |
| `test_the_resolver_walk_is_journalled_under_the_bases_story:565` | reshaped | `BS` rows 10, 12; `MB` (Finding 3) |
| `test_a_clean_build_records_no_bases_story:595` | reshaped | `BS` row 11 |
| `test_two_bases_in_one_run_share_one_bases_story:609` | reshaped | `BS` row 10 with a second build on the same fakes, or a standalone test (Finding 3) |
| `test_a_conflict_without_a_resolver_fails_for_a_human:632` | reshaped | `BS` row 13 |
| `test_a_conflict_with_no_store_fails_for_a_human:654` | reshaped | `BS` row 14 |
| `test_a_conflict_with_no_story_id_fails_for_a_human:668` | reshaped | `BS` row 15 |
| `test_two_conflicts_in_one_base_are_each_resolved:688` | reshaped | `BS` row 12 |
| `test_a_relaunch_after_a_resolved_conflict_dispatches_nothing:713` | reshaped | `BS` row 2 |
| `test_a_missing_run_id_falls_back_to_the_stores:733` | left | D2, Finding 5 |
| `test_a_resolver_that_gives_up_fails_the_base:750` | reshaped | `BS` row 16, `MB` |
| `test_a_stop_during_the_resolver_parks_it:782` | reshaped | `BS` row 17, `MB`; the stop inside the walk is `workflow`'s walk tests |
| `test_a_relaunch_after_an_escalation_does_not_re_dispatch:824` | reshaped | `BS` row 18 |
| `test_a_red_suite_after_a_resolved_conflict_fails_the_base:848` | reshaped | `BS` row 19 |
| `test_a_merge_in_progress_fails_for_a_human:873` | reshaped | `BS` row 18 |
| `test_the_resolver_card_is_base_and_the_story_id:899` | moved | `MB` |
| `test_a_resumed_resolver_parked_after_its_merge_continues_at_verify:904` | reshaped | `BS` row 23 (Finding 2) |
| `test_a_resumed_resolver_rewound_to_its_failed_turn_finishes_the_merge:955` | reshaped | `BS` row 24 (Finding 2) |
| `test_a_resumed_resolver_with_no_runner_factory_fails_for_a_human:989` | reshaped | `BS` row 25 |
| `test_a_failing_verify_fails_the_base:1014` | reshaped | `BS` row 22 |
| `test_an_empty_suite_is_judged_before_running:1029` | reshaped | `BS` rows 20, 21; `test_verify_suite` |
| `test_verification_runs_in_the_base_worktree:1047` | reshaped | `BS` row 1's journal (the worktree), `test_verify_suite` (the suite runs in the given folder) |
| `test_every_git_and_verify_call_runs_off_the_event_loop_thread:1064` | left | D1; card 03.5.5.2 |
| `test_git_and_verify_around_a_resolved_conflict_run_off_the_loop_thread:1098` | left | D1; card 03.5.5.2 |
| `test_cli_imports_catches_every_spelling_of_importing_cli:1180` | left | a test of the test helper; layering held by `xarch check --strict` |
| `test_cli_imports_ignores_imports_that_are_not_cli:1194` | left | same |
| `test_bases_source_never_imports_cli:1198` | left | `runs/application/` may not import `cli/`, held by `xarch check --strict` |
| `test_importing_bases_first_loads_no_cli_and_leaves_cli_and_orchestrate_importable:1205` | left | no import cycle to guard; layering held by `xarch` |

Findings (each ends with its closing):

1. No adapter carries the three ports to `workflow`'s and `runstore`'s controllers (and `runstore`'s contract has no
   `RecordStory`): the import cycle of `test_runs.md` Finding 4. `BasesService` is reached only with fakes. The
   maintainer's call.
2. `bases` over real git (two tips merged, a relaunch re-merging nothing, a removed or `rm -rf`'d worktree re-added, a
   sha tip, a conflict left in progress then resolved, a resumed resolver) is proved here as the calls `bases` makes
   and the answers it reads; that git answers as scripted is proved by `workflow`'s `test_ensure_worktree`,
   `test_merge_tip`, `test_check_ref`, `test_run_git` tables and the `git`-tier `test_git_cli.py::
   test_what_each_ensure_command_does_to_a_repository` and `test_git_cli_integrate.py::
   test_what_each_integrate_command_does_to_a_repository`. End to end: the replay.
3. That the resolver's story, subtask and phases land in a real store in the order story → subtask → phase, with a
   `done`, `parked` or `escalated` checkpoint, and that two bases in one run leave one `bases` story: the order of the
   calls is proved here, the store's upsert and the walk's journal by `runstore` and `workflow`; together they need the
   `RunRecords` and `SubtaskWalker` adapters. The maintainer's call.
4. `build` is synchronous; running it off the event loop is the merged-base lane's. Closed by card `06229e10`.
5. No `run_id` parameter and no fallback to the store's id: the walker is bound to its run. None, by design.
6. The resume refusal keeps `am`'s words "needs a store, a story id and a runner factory" though `unlit` has no runner
   factory; changing a text a person sees is a deviation the maintainer has not asked for. The maintainer's call.

`## Where each name went`: `BASES_STORY_ID`, `BASES_STORY_TITLE`, `BaseResult` → `domain/bases.py`; `BaseFailed` →
`domain/errors.py`; `resolver_card_id`, `_bases_story`, `_resolver_detail`, `_stopped_detail`, `_resolver_failure`,
the texts of `_missing_tips`/`build`, and `_verify`'s texts → `application/logic/merged_base.py`; `_missing_tips`,
`_in_progress_tip`, `_resolve_conflict`, `build` → `BasesService` over `WorkflowSteps.ref_exists`/`resolve_ref`,
`SubtaskWalker.walk_integrate`, `RunRecords`; `_verify`'s judgment → `workflow`'s `VerifySuite`.

#### 8. Out of scope

- Every adapter over another module's controller, and `RecordStory` in `runstore` (1.1, Finding 1).
- The merged-base lane and the base-only lane, running `build` off the loop, `BaseFailed` → stop and record (card
  03.5.5.2, `06229e10`); `orchestrate.py`'s plan of resolver cards (S4/S5).
- The milestone's integration (`integration.py`, card 03.5.3.2, `da5cbc72`), which reuses `VerifySuite`,
  `SubtaskWalker` and `RunRecords` and adds its own texts.
- Reading the resolver's checkpoint for a resume (card 03.5.4.2, `8742a042`).
- `runs`' controller use cases and the composition root (S8); the README's milestone-5 counts (S10).
- `tests/scenario/` is not touched.

#### 9. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at every commit. If `xarch` refuses a
port or a domain value as unused, it is named by `BasesService` or its fake test; if it still refuses, stop and say so.

---

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/runs/domain/bases.py` (create) | `BASES_STORY_ID`, `BASES_STORY_TITLE`, `BaseResult` |
| `unlit/modules/runs/domain/steps.py` (create) | `TipMerge`, `SuiteVerdict`, `WalkEnd`: what the workflow answers `runs` |
| `unlit/modules/runs/domain/errors.py` (modify) | add `BaseFailed`, `WorkflowStepError`, `UnfinishedMergeError`, `SubtaskWalkError` |
| `unlit/modules/runs/application/logic/merged_base.py` (create) | every text and pure decision of the merged base |
| `unlit/modules/runs/application/ports/workflow_steps.py` (modify) | five new methods |
| `unlit/modules/runs/application/ports/subtask_walker.py` (create) | `SubtaskWalker.walk_integrate` |
| `unlit/modules/runs/application/ports/run_records.py` (create) | `RunRecords.record_story`, `record_subtask` |
| `unlit/modules/runs/application/services/bases_service.py` (create) | `BasesService.build` |
| `tests/fakes/fake_workflow_steps.py` (modify) | scripts for the five new methods, a shared `journal` |
| `tests/fakes/fake_subtask_walker.py` (create) | `FakeSubtaskWalker` |
| `tests/fakes/fake_run_records.py` (create) | `FakeRunRecords` |
| `unlit/modules/workflow/contract/commands.py`, `results.py`, `__init__.py` (modify) | `VerifySuite` and its results |
| `unlit/modules/workflow/application/services/suite_verdict_service.py` (create) | `SuiteVerdictService.judge` |
| `unlit/modules/workflow/application/controller.py` (modify) | `verify_suite` |
| `tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/walk_rig.py` (modify) | pass the new service |
| `docs/project/engine-test-map/test_bases.md` (create), `README.md` (modify) | the test map |

Tests: `tests/modules/runs/domain/test_bases.py`, `test_steps.py`, `test_errors.py` (extend);
`tests/modules/runs/application/logic/test_merged_base.py`; `tests/modules/runs/application/ports/test_workflow_steps.py`
(extend), `test_subtask_walker.py`, `test_run_records.py`; `tests/modules/runs/application/services/test_bases_service.py`;
`tests/modules/workflow/application/test_verify_suite.py`.

---

### Task 1: The merged base's values, errors and rules (unit tier)

**Files:**
- Create: `unlit/modules/runs/domain/bases.py`
- Create: `unlit/modules/runs/domain/steps.py`
- Modify: `unlit/modules/runs/domain/errors.py` (append after `UnreadableProfileError`, line 92)
- Create: `unlit/modules/runs/application/logic/merged_base.py`
- Test: `tests/modules/runs/domain/test_bases.py`, `tests/modules/runs/domain/test_steps.py`,
  `tests/modules/runs/domain/test_errors.py` (extend), `tests/modules/runs/application/logic/test_merged_base.py`

**Interfaces:**
- Consumes: `StoryRun`, `SubtaskRun` (`unlit/modules/runs/domain/models.py`); `gate_context(commands, allow_no_verification)`
  (`unlit/modules/runs/application/logic/gate_context.py`).
- Produces:
  - `unlit.modules.runs.domain.bases`: `BASES_STORY_ID: str = "bases"`, `BASES_STORY_TITLE: str = "Merged bases"`,
    `BaseResult(branch: str, merged: tuple[str, ...], already_merged: tuple[str, ...], resolved: tuple[str, ...])`.
  - `unlit.modules.runs.domain.steps`: `TipMerge(conflict: bool, already_merged: bool, files: tuple[str, ...])`,
    `SuiteVerdict(kind: Literal["verified", "missing", "failed"], detail: str = "")`,
    `WalkEnd(status: Literal["done", "escalated", "stopped"], failed_phase: str | None = None, detail: str | None = None)`.
  - `unlit.modules.runs.domain.errors`: `BaseFailed(detail, *, stopped=False)` (`.detail`, `.stopped`),
    `WorkflowStepError(message)`, `UnfinishedMergeError(worktree: str, message: str)` (`.worktree`),
    `SubtaskWalkError(message)`.
  - `unlit.modules.runs.application.logic.merged_base`: `RESUMED_LABEL`, `MERGE_HEAD`, `resolver_card_id(story_id)`,
    `bases_story()`, `resolver_subtask(story_id, branch, base_branch, worktree)`, `resolver_context(tip, files, commands,
    allow_no_verification)`, `commit_of(tip)`, `no_tips_message(branch)`, `missing_tips_detail(branch, missing,
    repo_dir)`, `not_a_commit_message(tip, worktree)`, `no_resume_resolver_detail(branch, worktree)`,
    `unfinished_merge_detail(branch, message)`, `no_resolver_detail(tip, branch, files, worktree)`,
    `resolver_detail(tip, branch, worktree, end)`, `stopped_detail(tip, branch, worktree, end)`,
    `walk_failure(tip, branch, worktree, end) -> BaseFailed | None`, `verdict_failure(branch, worktree, verdict) ->
    BaseFailed | None`, `is_already_merged(merge, tip, resolved) -> bool`.

- [ ] **Step 1: Write the failing domain tests**

Run `uv run xarch where tests/modules/runs/domain/test_bases.py` and `... test_steps.py` first (unit tier, may import
`runs/domain/`).

Create `tests/modules/runs/domain/test_bases.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.bases import BASES_STORY_ID, BASES_STORY_TITLE, BaseResult


def test_a_base_result_keeps_its_fields_in_order_and_is_frozen():
    result = BaseResult("m7/base-s9", ("m7/b",), ("m7/c",), ("m7/b",))
    assert ([field.name for field in dataclasses.fields(BaseResult)], dataclasses.astuple(result)) == (
        ["branch", "merged", "already_merged", "resolved"],
        ("m7/base-s9", ("m7/b",), ("m7/c",), ("m7/b",)),
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.branch = "other"


def test_the_bases_story_is_named_bases_and_titled_merged_bases():
    assert (BASES_STORY_ID, BASES_STORY_TITLE) == ("bases", "Merged bases")
```

Create `tests/modules/runs/domain/test_steps.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd


@pytest.mark.parametrize("value, same, field", [
    pytest.param(TipMerge(conflict=True, files=("a.py",), already_merged=False), TipMerge(True, False, ("a.py",)), "conflict",
                 id="a tip merge"),
    pytest.param(SuiteVerdict(kind="failed", detail="red"), SuiteVerdict("failed", "red"), "kind", id="a suite verdict"),
    pytest.param(WalkEnd(status="escalated", failed_phase="resolve", detail="gave up"), WalkEnd("escalated", "resolve", "gave up"),
                 "status", id="a walk end"),
])
def test_each_step_value_is_frozen_and_compares_by_value(value, same, field):
    assert value == same
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_the_defaults():
    assert (SuiteVerdict("verified").detail, WalkEnd("done").failed_phase, WalkEnd("done").detail) == ("", None, None)
```

Extend `tests/modules/runs/domain/test_errors.py`. Replace its import block (lines 5-16) with:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BaseFailed,
    CensusOrderError,
    CheckpointMismatchError,
    DependencyCycleError,
    InvalidProfileError,
    MilestoneNotFoundError,
    NotResumableError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    UnfinishedMergeError,
    UnreadableProfileError,
    WorkflowStepError,
)
```

and append at the end of the file:

```python


@pytest.mark.parametrize("error, detail, stopped", [
    pytest.param(BaseFailed("why"), "why", False, id="a real failure by default"),
    pytest.param(BaseFailed("parked", stopped=True), "parked", True, id="a stopped base"),
])
def test_a_failed_base_keeps_its_detail_and_whether_it_was_stopped(error, detail, stopped):
    assert (str(error), error.detail, error.stopped, isinstance(error, Exception), isinstance(error, RuntimeError)) == (
        detail, detail, stopped, True, False,
    )


def test_an_unfinished_merge_keeps_its_worktree_and_message():
    error = UnfinishedMergeError("/w/wt", "a merge is already in progress in /w/wt")
    assert (error.worktree, str(error), isinstance(error, RuntimeError)) == (
        "/w/wt", "a merge is already in progress in /w/wt", True,
    )


@pytest.mark.parametrize("refusal, name", [
    pytest.param(WorkflowStepError, "WorkflowStepError", id="a workflow step failed"),
    pytest.param(SubtaskWalkError, "SubtaskWalkError", id="a walk was refused"),
])
def test_a_workflow_failure_carries_the_workflow_s_message(refusal, name):
    error = refusal("git exited 128")
    assert (str(error), isinstance(error, RuntimeError), type(error).__name__) == ("git exited 128", True, name)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_bases.py tests/modules/runs/domain/test_steps.py tests/modules/runs/domain/test_errors.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.bases'` (and `steps`),
`ImportError: cannot import name 'BaseFailed'`.

- [ ] **Step 3: Write the domain code**

Create `unlit/modules/runs/domain/bases.py`:

```python
from dataclasses import dataclass

BASES_STORY_ID = "bases"
"""The story every base resolver's subtask hangs from."""

BASES_STORY_TITLE = "Merged bases"
"""The title of the `bases` story."""


@dataclass(frozen=True)
class BaseResult:
    """A merged base, built and verified.

    `merged` and `already_merged` list the tips after the first, in the order given; `resolved` lists the tips a
    resolver merged, which are in `merged` too.
    """

    branch: str
    merged: tuple[str, ...]
    already_merged: tuple[str, ...]
    resolved: tuple[str, ...]
```

Create `unlit/modules/runs/domain/steps.py`:

```python
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class TipMerge:
    """What merging one tip did: whether git stopped on a conflict, left in progress, whether the tip was already
    merged, and the unmerged `files` in git's order."""

    conflict: bool
    already_merged: bool
    files: tuple[str, ...]


@dataclass(frozen=True)
class SuiteVerdict:
    """A verification suite's verdict: `verified` (passed, or empty and allowed to be skipped), `missing` (empty and not
    allowed; nothing ran) or `failed` (a command failed). `detail` says why for the last two, `""` otherwise."""

    kind: Literal["verified", "missing", "failed"]
    detail: str = ""


@dataclass(frozen=True)
class WalkEnd:
    """How a walk of one subtask ended: `done`, `escalated` or `stopped`; `failed_phase` the phase it ended at and
    `detail` why, each `None` when there is none."""

    status: Literal["done", "escalated", "stopped"]
    failed_phase: str | None = None
    detail: str | None = None
```

Append to `unlit/modules/runs/domain/errors.py`:

```python


class BaseFailed(Exception):
    """The merged base could not be built; a person reads `detail`, which is also the message.

    `stopped` is true only when a stop parked the base's resolver; every other failure is a real failure.
    """

    def __init__(self, detail: str, *, stopped: bool = False) -> None:
        self.detail = detail
        self.stopped = stopped
        super().__init__(detail)


class WorkflowStepError(RuntimeError):
    """A workflow step failed: git failed, the repository's lock wait ran out, or a verification command could not
    start. The message is the workflow's."""


class UnfinishedMergeError(RuntimeError):
    """A merge was already in progress in `worktree`, so no new merge started; the message, the workflow's, tells a
    person to finish it."""

    def __init__(self, worktree: str, message: str) -> None:
        self.worktree = worktree
        super().__init__(message)


class SubtaskWalkError(RuntimeError):
    """The workflow refused a walk, or a journal write of the walk gave up. The message is the workflow's."""
```

- [ ] **Step 4: Run the domain tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/`
Expected: all pass.

- [ ] **Step 5: Write the failing logic test**

Run `uv run xarch where tests/modules/runs/application/logic/test_merged_base.py` (unit tier). Create it:

```python
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.merged_base import (
    MERGE_HEAD,
    RESUMED_LABEL,
    bases_story,
    commit_of,
    is_already_merged,
    missing_tips_detail,
    no_resolver_detail,
    no_resume_resolver_detail,
    no_tips_message,
    not_a_commit_message,
    resolver_card_id,
    resolver_context,
    resolver_detail,
    resolver_subtask,
    stopped_detail,
    unfinished_merge_detail,
    verdict_failure,
    walk_failure,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

BRANCH = "m7/base-s9"
WT = Path("/w/repo/.claude/worktrees/m7/base-s9")
ESCALATED = WalkEnd("escalated", "resolve", "the resolver gave up")
STOPPED = WalkEnd("stopped", None, "stopped before verify")
ESCALATED_TEXT = (
    "the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'resolve' ended escalated (the"
    " resolver gave up). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9; a human"
    " must finish the merge there, then relaunch."
)
STOPPED_TEXT = (
    "the resolver merging m7/b into the merged base m7/base-s9 was stopped (stopped before verify). The branch and"
    " worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9, with a parked checkpoint to continue from."
)
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
HELD = TipMerge(conflict=False, files=(), already_merged=True)
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)


def test_the_resolver_card_is_base_and_the_story_id():
    assert resolver_card_id("1c61cb95") == "base-1c61cb95"


def test_the_bases_story_is_recorded_started_at_level_0():
    assert bases_story() == StoryRun(card_id="bases", title="Merged bases", level=0, status="started")


def test_the_resolver_subtask_is_started_on_the_base_in_its_worktree():
    assert resolver_subtask("s9", BRANCH, "m7/a", WT) == SubtaskRun(
        card_id="base-s9", branch=BRANCH, base_branch="m7/a", status="started", worktree_path=WT,
    )


@pytest.mark.parametrize("allow", [
    pytest.param(False, id="no opt-out"),
    pytest.param(True, id="opted out"),
])
def test_the_resolver_context_names_the_tip_and_files_then_the_gate(allow):
    context = resolver_context("m7/b", ("src/app.py", "README.md"), ("uv run pytest",), allow)
    assert (context, list(context)) == (
        {
            "merge_tip": "m7/b", "conflict_files": ["src/app.py", "README.md"], "suite_cmds": ["uv run pytest"],
            "allow_no_verification": allow, "caller_provided": False, "provided_verification": None,
        },
        ["merge_tip", "conflict_files", "suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"],
    )


def test_the_refs_a_resume_reads():
    assert (MERGE_HEAD, commit_of("m7/b"), RESUMED_LABEL) == ("MERGE_HEAD", "m7/b^{commit}", "the tip it was resolving")


@pytest.mark.parametrize("text, whole", [
    pytest.param(no_tips_message(BRANCH), "bases.build needs at least one blocker tip to build m7/base-s9, got none",
                 id="no tips"),
    pytest.param(missing_tips_detail(BRANCH, ["m7/a", "m7/b"], Path("/w/repo")),
                 "cannot build the merged base m7/base-s9: blocker tip m7/a, m7/b does not exist in /w/repo",
                 id="missing tips"),
    pytest.param(not_a_commit_message("m7/b", WT), "m7/b does not name a commit in /w/repo/.claude/worktrees/m7/base-s9",
                 id="a tip that names no commit"),
    pytest.param(no_resume_resolver_detail(BRANCH, WT),
                 "cannot continue the resolver of the merged base m7/base-s9: continuing it needs a store, a story id and a"
                 " runner factory; the worktree is left as it is in /w/repo/.claude/worktrees/m7/base-s9",
                 id="a resume with no resolver"),
    pytest.param(unfinished_merge_detail(BRANCH, "a merge is already in progress in /w/wt"),
                 "cannot build the merged base m7/base-s9: a merge is already in progress in /w/wt",
                 id="an unfinished merge"),
    pytest.param(no_resolver_detail("m7/b", BRANCH, ("src/app.py", "README.md"), WT),
                 "conflict merging m7/b into the merged base m7/base-s9 (src/app.py, README.md): no resolver is available,"
                 " so the merge is left in progress in /w/repo/.claude/worktrees/m7/base-s9 for a human",
                 id="a conflict with no resolver"),
    pytest.param(resolver_detail("m7/b", BRANCH, WT, ESCALATED), ESCALATED_TEXT, id="an escalated resolver"),
    pytest.param(resolver_detail("m7/b", BRANCH, WT, WalkEnd("escalated")),
                 "the resolver did not finish merging m7/b into the merged base m7/base-s9: phase None ended escalated"
                 " (None). The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7/base-s9; a human"
                 " must finish the merge there, then relaunch.",
                 id="an escalation with no phase and no detail"),
    pytest.param(stopped_detail("m7/b", BRANCH, WT, STOPPED), STOPPED_TEXT, id="a stopped resolver"),
])
def test_each_text_is_whole(text, whole):
    assert text == whole


@pytest.mark.parametrize("end, then", [
    pytest.param(WalkEnd("done"), None, id="done passes"),
    pytest.param(ESCALATED, (ESCALATED_TEXT, False), id="escalated fails the base"),
    pytest.param(STOPPED, (STOPPED_TEXT, True), id="stopped parks the base"),
])
def test_walk_failure(end, then):
    failure = walk_failure("m7/b", BRANCH, WT, end)
    assert (None if failure is None else (failure.detail, failure.stopped)) == then


@pytest.mark.parametrize("verdict, then", [
    pytest.param(SuiteVerdict("verified"), None, id="verified passes"),
    pytest.param(SuiteVerdict("missing", "none given"), ("the merged base m7/base-s9 has no verification: none given", False),
                 id="missing fails the base"),
    pytest.param(SuiteVerdict("failed", RED),
                 (f"the merged base m7/base-s9 failed its verification in /w/repo/.claude/worktrees/m7/base-s9: {RED}", False),
                 id="failed fails the base naming the worktree"),
])
def test_verdict_failure(verdict, then):
    failure = verdict_failure(BRANCH, WT, verdict)
    assert (None if failure is None else (failure.detail, failure.stopped)) == then


@pytest.mark.parametrize("merge, resolved, then", [
    pytest.param(HELD, (), True, id="already merged and not resolved"),
    pytest.param(HELD, ("m7/b",), False, id="already merged but resolved by this build"),
    pytest.param(CLEAN, (), False, id="merged now"),
])
def test_is_already_merged(merge, resolved, then):
    assert is_already_merged(merge, "m7/b", resolved) is then
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_merged_base.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.merged_base'`.

- [ ] **Step 7: Write the logic**

Create `unlit/modules/runs/application/logic/merged_base.py`:

```python
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.domain.bases import BASES_STORY_ID, BASES_STORY_TITLE
from unlit.modules.runs.domain.errors import BaseFailed
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

MERGE_HEAD = "MERGE_HEAD"
"""The ref that names the tip an unfinished merge is merging."""

RESUMED_LABEL = "the tip it was resolving"
"""What a resumed resolver's tip is called when none of the base's tips is the one its unfinished merge is merging."""


def resolver_card_id(story_id: str) -> str:
    """The subtask a story's base resolver walks under: `base-<story_id>`."""
    return f"base-{story_id}"


def bases_story() -> StoryRun:
    """The story every base resolver's subtask hangs from: card `bases`, titled `Merged bases`, level 0, `started`."""
    return StoryRun(card_id=BASES_STORY_ID, title=BASES_STORY_TITLE, level=0, status="started")


def resolver_subtask(story_id: str, branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask `resolver_card_id(story_id)` on `branch`, cut from `base_branch`, in `worktree`."""
    return SubtaskRun(
        card_id=resolver_card_id(story_id), branch=branch, base_branch=base_branch, status="started", worktree_path=worktree,
    )


def resolver_context(tip: str, files: Sequence[str], commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]:
    """The binding keys a resolver walk adds, in this order: `merge_tip`, `conflict_files` (a new list of `files`), then
    the four keys of `gate_context(commands, allow_no_verification)`."""
    return {"merge_tip": tip, "conflict_files": list(files), **gate_context(commands, allow_no_verification)}


def commit_of(tip: str) -> str:
    """The ref that names the commit `tip` points at: `<tip>^{commit}`."""
    return f"{tip}^{{commit}}"


def no_tips_message(branch: str) -> str:
    """Why a base with no blocker tip is refused."""
    return f"bases.build needs at least one blocker tip to build {branch}, got none"


def missing_tips_detail(branch: str, missing: Sequence[str], repo_dir: Path) -> str:
    """Why a base whose blocker tips do not all exist fails: the missing tips, in the order given, joined by `, `."""
    return f"cannot build the merged base {branch}: blocker tip {', '.join(missing)} does not exist in {repo_dir}"


def not_a_commit_message(tip: str, worktree: Path) -> str:
    """Why a tip that names no commit in `worktree` cannot be compared with an unfinished merge."""
    return f"{tip} does not name a commit in {worktree}"


def no_resume_resolver_detail(branch: str, worktree: Path) -> str:
    """Why a resolver to continue cannot be continued without a walker, the run's records and a story id."""
    return (
        f"cannot continue the resolver of the merged base {branch}: continuing it needs a store, a story id and a runner"
        f" factory; the worktree is left as it is in {worktree}"
    )


def unfinished_merge_detail(branch: str, message: str) -> str:
    """Why a base whose worktree still holds an earlier unfinished merge fails; `message` is the workflow's."""
    return f"cannot build the merged base {branch}: {message}"


def no_resolver_detail(tip: str, branch: str, files: Sequence[str], worktree: Path) -> str:
    """Why a conflict with no resolver available fails for a person: the tip, the unmerged files joined by `, `, and the
    worktree the merge is left in."""
    return (
        f"conflict merging {tip} into the merged base {branch} ({', '.join(files)}): no resolver is available, so the merge"
        f" is left in progress in {worktree} for a human"
    )


def resolver_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a resolver that did not finish failed the base: the phase (as `repr`), the status and the detail."""
    return (
        f"the resolver did not finish merging {tip} into the merged base {branch}: phase {end.failed_phase!r} ended"
        f" {end.status} ({end.detail}). The branch and worktree are left as they are in {worktree}; a human must finish"
        " the merge there, then relaunch."
    )


def stopped_detail(tip: str, branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a stopped resolver parked the base."""
    return (
        f"the resolver merging {tip} into the merged base {branch} was stopped ({end.detail}). The branch and worktree are"
        f" left as they are in {worktree}, with a parked checkpoint to continue from."
    )


def walk_failure(tip: str, branch: str, worktree: Path, end: WalkEnd) -> BaseFailed | None:
    """`None` for a `done` walk; a stopped one is `BaseFailed(stopped_detail, stopped=True)`; any other is
    `BaseFailed(resolver_detail)`."""
    if end.status == "stopped":
        return BaseFailed(stopped_detail(tip, branch, worktree, end), stopped=True)
    if end.status != "done":
        return BaseFailed(resolver_detail(tip, branch, worktree, end))
    return None


def verdict_failure(branch: str, worktree: Path, verdict: SuiteVerdict) -> BaseFailed | None:
    """`None` for a `verified` suite; a `missing` or `failed` one is the `BaseFailed` that says so, with its detail."""
    if verdict.kind == "missing":
        return BaseFailed(f"the merged base {branch} has no verification: {verdict.detail}")
    if verdict.kind == "failed":
        return BaseFailed(f"the merged base {branch} failed its verification in {worktree}: {verdict.detail}")
    return None


def is_already_merged(merge: TipMerge, tip: str, resolved: Sequence[str]) -> bool:
    """Whether `tip` is reported `already_merged`: the merge found it already merged and no resolver of this build
    merged it."""
    return merge.already_merged and tip not in resolved
```

- [ ] **Step 8: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/runs/` — expected: all pass.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict` — expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/domain/bases.py unlit/modules/runs/domain/steps.py unlit/modules/runs/domain/errors.py \
  unlit/modules/runs/application/logic/merged_base.py tests/modules/runs/domain/test_bases.py \
  tests/modules/runs/domain/test_steps.py tests/modules/runs/domain/test_errors.py \
  tests/modules/runs/application/logic/test_merged_base.py
git commit -m "feat(runs): the merged base's values, errors and rules"
```

---

### Task 2: `WorkflowSteps` gains the five steps a merged base needs, and its fake scripts them

**Files:**
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py` (whole file)
- Modify: `tests/fakes/fake_workflow_steps.py` (whole file)
- Test: `tests/modules/runs/application/ports/test_workflow_steps.py` (append; lines 1-42 untouched except the import block)

**Interfaces:**
- Consumes: `TipMerge`, `SuiteVerdict` (Task 1); `WorkflowStepError`, `UnfinishedMergeError` (Task 1, docstrings and tests).
- Produces:
  - `WorkflowSteps.ref_exists(repo: Path, ref: str) -> bool`, `resolve_ref(repo: Path, ref: str) -> str | None`,
    `ensure_worktree(branch: str, base: str, worktree: Path, repo_dir: Path) -> None`, `merge_tip(repo_dir: Path,
    worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge`, `verify_suite(worktree: Path,
    commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict`.
  - `FakeWorkflowSteps(answers=None, *, refs=None, resolved=None, ensured=None, merges=None,
    verdict=SuiteVerdict("verified"), journal=None)`; `.journal` holds the tuples `("ref_exists", repo, ref)`,
    `("resolve_ref", repo, ref)`, `("ensure_worktree", branch, base, worktree, repo_dir)`, `("merge_tip", repo_dir,
    worktree, integration_branch, base_branch, tip)`, `("verify_suite", worktree, commands, allow_no_verification)`.

- [ ] **Step 1: Write the failing port tests**

In `tests/modules/runs/application/ports/test_workflow_steps.py`, replace the import block (lines 1-6) with:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge
```

Leave lines 7-42 (the constants and the four `run_git` tests) exactly as they are, and append:

```python


WT = Path("/w/repo/.claude/worktrees/m7/base")
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("a.py",), already_merged=False)
RED = SuiteVerdict("failed", "verification failed: pytest — exit 1 — 1 failed")
BROKE = WorkflowStepError("fatal: not a git repository")
UNFINISHED = UnfinishedMergeError(str(WT), f"a merge is already in progress in {WT}")
REFUSED = ValueError("verify.run_suite needs an existing absolute worktree directory, got PosixPath('/nowhere')")


def test_each_step_answers_its_script_and_journals_its_call():
    journal: list[tuple] = []
    port: WorkflowSteps = FakeWorkflowSteps(
        refs={"m7/a": True, "m7/gone": False},
        resolved={"MERGE_HEAD": "f" * 40, "ORIG_HEAD": None},
        merges={"m7/b": CLEAN, "m7/c": CONFLICT},
        verdict=RED,
        journal=journal,
    )
    answers = (
        port.ref_exists(REPO, "m7/a"),
        port.ref_exists(REPO, "m7/gone"),
        port.resolve_ref(WT, "MERGE_HEAD"),
        port.resolve_ref(WT, "ORIG_HEAD"),
        port.ensure_worktree("m7/base", "m7/a", WT, REPO),
        port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/b"),
        port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/c"),
        port.verify_suite(WT, ("pytest",), False),
    )
    assert (answers, journal) == (
        (True, False, "f" * 40, None, None, CLEAN, CONFLICT, RED),
        [
            ("ref_exists", REPO, "m7/a"),
            ("ref_exists", REPO, "m7/gone"),
            ("resolve_ref", WT, "MERGE_HEAD"),
            ("resolve_ref", WT, "ORIG_HEAD"),
            ("ensure_worktree", "m7/base", "m7/a", WT, REPO),
            ("merge_tip", REPO, WT, "m7/base", "m7/a", "m7/b"),
            ("merge_tip", REPO, WT, "m7/base", "m7/a", "m7/c"),
            ("verify_suite", WT, ("pytest",), False),
        ],
    )


def test_an_unscripted_verdict_is_verified():
    port: WorkflowSteps = FakeWorkflowSteps()
    assert port.verify_suite(WT, (), True) == SuiteVerdict("verified")


@pytest.mark.parametrize("fake, call, raised", [
    pytest.param(FakeWorkflowSteps(resolved={"MERGE_HEAD": BROKE}), lambda port: port.resolve_ref(WT, "MERGE_HEAD"), BROKE,
                 id="a scripted resolve failure"),
    pytest.param(FakeWorkflowSteps(ensured=BROKE), lambda port: port.ensure_worktree("m7/base", "m7/a", WT, REPO), BROKE,
                 id="a scripted ensure failure"),
    pytest.param(FakeWorkflowSteps(merges={"m7/b": UNFINISHED}),
                 lambda port: port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/b"), UNFINISHED, id="a scripted unfinished merge"),
    pytest.param(FakeWorkflowSteps(verdict=REFUSED), lambda port: port.verify_suite(WT, ("pytest",), False), REFUSED,
                 id="a scripted verify refusal"),
])
def test_a_scripted_exception_is_raised_after_the_call_is_journalled(fake, call, raised):
    with pytest.raises(type(raised)) as caught:
        call(fake)
    assert (caught.value, len(fake.journal)) == (raised, 1)


@pytest.mark.parametrize("call, message", [
    pytest.param(lambda port: port.ref_exists(REPO, "m7/x"), "no ref answer scripted for 'm7/x'", id="an unscripted ref"),
    pytest.param(lambda port: port.resolve_ref(WT, "MERGE_HEAD"), "no resolved ref scripted for 'MERGE_HEAD'",
                 id="an unscripted resolved ref"),
    pytest.param(lambda port: port.merge_tip(REPO, WT, "m7/base", "m7/a", "m7/x"), "no merge scripted for 'm7/x'",
                 id="an unscripted tip"),
])
def test_an_unscripted_ref_or_tip_is_a_bug_of_the_test(call, message):
    with pytest.raises(LookupError) as raised:
        call(FakeWorkflowSteps())
    assert str(raised.value) == message
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/ports/test_workflow_steps.py`
Expected: FAIL — `TypeError: FakeWorkflowSteps.__init__() got an unexpected keyword argument 'refs'` (collection error
from the parametrize rows); the four old tests are not reached until it collects.

- [ ] **Step 3: Extend the port**

Replace `unlit/modules/runs/application/ports/workflow_steps.py` with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` raises `ValueError`, its message the workflow's refusal, for an input the workflow
    refuses before git runs, and `WorkflowStepError`, its message the workflow's, when a step failed.
    """

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        """Run `git -C <repo> <argv...>` once; this port knows nothing of what `argv` does.

        Returns git's whole stdout, untouched, when git exited 0, or `None` when git exited non-zero or could not
        start. Raises `ValueError`, its message the workflow's refusal, when `repo` is not absolute or `argv` is empty.
        """
        ...

    def ref_exists(self, repo: Path, ref: str) -> bool:
        """Whether `ref` resolves in the repository at `repo` (`rev-parse --verify --quiet <ref>`), with no lock.

        `ValueError` for a relative `repo` or a blank `ref`; `WorkflowStepError` for any git failure other than git's
        exit 1, which is never read as absent.
        """
        ...

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        """The sha `rev-parse --verify --quiet <ref>` prints in `repo`, stripped, or `None` when git exits 1.

        `ValueError` for a refused input; `WorkflowStepError` for any other git failure.
        """
        ...

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, a missing branch
        cut from `base`; an existing branch or worktree is reused, and `base` is never fast-forwarded.

        `ValueError` for a refused input; `WorkflowStepError` for a git failure or a lock wait that ran out.
        """
        ...

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        """Merge `tip` into `integration_branch`, checked out at `worktree` (made from `base_branch` when missing).

        A conflict is a `TipMerge` with `conflict` true, the merge left in progress. `UnfinishedMergeError` when a merge
        was already in progress in `worktree`: nothing ran. `ValueError` for a refused input; `WorkflowStepError` for a
        git failure or a lock wait that ran out.
        """
        ...

    def verify_suite(self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict:
        """Judge the verification suite `commands` in `worktree`.

        An empty suite is `missing`, nothing run, unless `allow_no_verification`, when it is `verified`. Otherwise the
        commands run in order, stopping at the first that fails: `verified` when all pass, else `failed` with why.
        `ValueError` for a refused input (a `worktree` that is not an existing absolute folder, malformed commands);
        `WorkflowStepError` when a command cannot start.
        """
        ...
```

- [ ] **Step 4: Extend the fake**

Replace `tests/fakes/fake_workflow_steps.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge


class FakeWorkflowSteps:
    """`WorkflowSteps` answering from scripts.

    `run_git` answers git from `answers`, keyed by `argv`: a `str` or `None` answer is returned on every call with that
    `argv`, whatever the `repo`, and `calls` holds every `(repo, argv)` in order, an unscripted one included. Every other
    method first appends its call to `journal` (the list given, kept as that very object, else a new list) as a tuple
    led by the method's name and followed by its arguments in order, then answers: `ref_exists` from `refs` and
    `resolve_ref` from `resolved`, each keyed by the ref; `merge_tip` from `merges`, keyed by the tip; `ensure_worktree`
    with `None`, or by raising `ensured` when it is set; `verify_suite` with `verdict`. A scripted exception is raised
    instead of answered. An unscripted `argv`, ref or tip raises `LookupError`, a bug of the test and never a git
    failure.
    """

    def __init__(
        self,
        answers: Mapping[tuple[str, ...], str | None] | None = None,
        *,
        refs: Mapping[str, bool] | None = None,
        resolved: Mapping[str, str | None | Exception] | None = None,
        ensured: Exception | None = None,
        merges: Mapping[str, TipMerge | Exception] | None = None,
        verdict: SuiteVerdict | Exception = SuiteVerdict("verified"),
        journal: list[tuple] | None = None,
    ) -> None:
        self.answers: dict[tuple[str, ...], str | None] = dict(answers or {})
        self.calls: list[tuple[Path, tuple[str, ...]]] = []
        self.refs: dict[str, bool] = dict(refs or {})
        self.resolved: dict[str, str | None | Exception] = dict(resolved or {})
        self.ensured = ensured
        self.merges: dict[str, TipMerge | Exception] = dict(merges or {})
        self.verdict = verdict
        self.journal: list[tuple] = journal if journal is not None else []

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        self.calls.append((repo, argv))
        if argv not in self.answers:
            raise LookupError(f"no git answer scripted for {argv!r}")
        return self.answers[argv]

    def ref_exists(self, repo: Path, ref: str) -> bool:
        self.journal.append(("ref_exists", repo, ref))
        if ref not in self.refs:
            raise LookupError(f"no ref answer scripted for {ref!r}")
        return self.refs[ref]

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        self.journal.append(("resolve_ref", repo, ref))
        if ref not in self.resolved:
            raise LookupError(f"no resolved ref scripted for {ref!r}")
        return _answer(self.resolved[ref])

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        self.journal.append(("ensure_worktree", branch, base, worktree, repo_dir))
        if self.ensured is not None:
            raise self.ensured

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        self.journal.append(("merge_tip", repo_dir, worktree, integration_branch, base_branch, tip))
        if tip not in self.merges:
            raise LookupError(f"no merge scripted for {tip!r}")
        return _answer(self.merges[tip])

    def verify_suite(self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict:
        self.journal.append(("verify_suite", worktree, commands, allow_no_verification))
        return _answer(self.verdict)


def _answer[T](answer: T | Exception) -> T:
    if isinstance(answer, Exception):
        raise answer
    return answer
```

- [ ] **Step 5: Run the port tests and the gates**

Run: `uv run pytest -q tests/modules/runs/` — expected: all pass, including the four old `run_git` tests and
`tests/modules/runs/application/services/test_base_branch_service.py` (which builds `FakeWorkflowSteps(given)`
positionally).
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict` — expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py tests/fakes/fake_workflow_steps.py \
  tests/modules/runs/application/ports/test_workflow_steps.py
git commit -m "feat(runs): WorkflowSteps checks and resolves refs, ensures a worktree, merges a tip and verifies a suite"
```

---

### Task 3: `SubtaskWalker`, `RunRecords` and `BasesService.build`

**Files:**
- Create: `unlit/modules/runs/application/ports/subtask_walker.py`
- Create: `unlit/modules/runs/application/ports/run_records.py`
- Create: `tests/fakes/fake_subtask_walker.py`
- Create: `tests/fakes/fake_run_records.py`
- Create: `unlit/modules/runs/application/services/bases_service.py`
- Test: `tests/modules/runs/application/ports/test_subtask_walker.py`, `tests/modules/runs/application/ports/test_run_records.py`,
  `tests/modules/runs/application/services/test_bases_service.py`

**Interfaces:**
- Consumes: everything Task 1 and Task 2 produce; `worktree_for(repo_dir, branch)`
  (`unlit/modules/runs/application/logic/worktree_path.py`); `RootPlan` (`unlit/modules/runs/domain/stack.py`);
  `StopSignal` (`unlit/kernel/stop.py`); `CheckpointMismatchError` (`unlit/modules/runs/domain/errors.py`).
- Produces:
  - `SubtaskWalker.walk_integrate(*, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...],
    extra_context: Mapping[str, object], stop: StopSignal | None, resume_from: object | None) -> WalkEnd`.
  - `RunRecords.record_story(story: StoryRun) -> None`, `RunRecords.record_subtask(story_id: str, subtask: SubtaskRun) -> None`.
  - `FakeSubtaskWalker(ends=(), journal=None)`, `FakeRunRecords(journal=None)`.
  - `BasesService(steps: WorkflowSteps, walker: SubtaskWalker | None = None, records: RunRecords | None = None)`;
    `BasesService.build(root: RootPlan, tips: Sequence[str], *, repo_dir: Path, commands: Sequence[str],
    allow_no_verification: bool, story_id: str | None, stop: StopSignal | None, resume_from: object | None = None) ->
    BaseResult`. Later cards (03.5.5.2 the merged-base lane, 03.5.3.2 integration) call it.

These three ports-and-user pieces land in one commit: `xarch check --strict` reports a port nothing in the app names as
`dead-code`.

- [ ] **Step 1: Write the failing port tests**

Create `tests/modules/runs/application/ports/test_subtask_walker.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd

REPO = Path("/w/repo")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started")
STOP = StopSignal()


def walk(port: SubtaskWalker, tip: str, resume_from: object | None = None) -> WalkEnd:
    return port.walk_integrate(
        story_id="bases", subtask=SUBTASK, repo_dir=REPO, commands=("pytest",), extra_context={"merge_tip": tip},
        stop=STOP, resume_from=resume_from,
    )


def test_ends_are_answered_in_order_and_each_walk_is_journalled():
    journal: list[tuple] = []
    port = FakeSubtaskWalker([WalkEnd("done"), WalkEnd("escalated", "verify", "red")], journal)
    answers = (walk(port, "m7/b"), walk(port, "m7/c", "checkpoint 7"))
    assert (answers, journal) == (
        (WalkEnd("done"), WalkEnd("escalated", "verify", "red")),
        [
            ("walk_integrate", "bases", SUBTASK, REPO, ("pytest",), {"merge_tip": "m7/b"}, STOP, None),
            ("walk_integrate", "bases", SUBTASK, REPO, ("pytest",), {"merge_tip": "m7/c"}, STOP, "checkpoint 7"),
        ],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(SubtaskWalkError("a journal write gave up"), id="a refused walk"),
    pytest.param(CheckpointMismatchError("saved under another digest"), id="a checkpoint of another digest"),
])
def test_a_scripted_exception_is_raised(raised):
    port = FakeSubtaskWalker([raised])
    with pytest.raises(type(raised)) as caught:
        walk(port, "m7/b")
    assert (caught.value, len(port.journal)) == (raised, 1)


def test_a_walk_past_the_last_end_is_a_bug_of_the_test():
    port = FakeSubtaskWalker([WalkEnd("done")])
    walk(port, "m7/b")
    with pytest.raises(LookupError) as raised:
        walk(port, "m7/c")
    assert str(raised.value) == "no walk end scripted for walk 2"
```

Create `tests/modules/runs/application/ports/test_run_records.py`:

```python
from pathlib import Path

from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun

STORY = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started", worktree_path=Path("/w/wt"))


def test_both_writes_are_journalled_in_order_into_a_shared_journal():
    journal: list[tuple] = [("before",)]
    port: RunRecords = FakeRunRecords(journal)
    port.record_story(STORY)
    port.record_subtask("bases", SUBTASK)
    port.record_subtask("bases", SUBTASK)
    assert journal == [("before",), ("record_story", STORY), ("record_subtask", "bases", SUBTASK),
                       ("record_subtask", "bases", SUBTASK)]
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/ports/test_subtask_walker.py tests/modules/runs/application/ports/test_run_records.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'tests.fakes.fake_subtask_walker'` (and
`fake_run_records`).

- [ ] **Step 3: Write the two ports and their fakes**

Create `unlit/modules/runs/application/ports/subtask_walker.py`:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd


class SubtaskWalker(Protocol):
    """What `runs` needs to walk a subtask through a workflow. A walker is bound to one run (its id, its folder and its
    agent settings) by whoever builds it."""

    def walk_integrate(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: object | None,
    ) -> WalkEnd:
        """Walk `subtask` of story `story_id` through the `integrate` workflow to an end, and say how it ended.

        `extra_context` holds more binding keys; `stop` is the walk's only stop, or `None`; `resume_from` is a saved
        checkpoint, as the run's records hand it back, passed through untouched, or `None` to start at the first phase.
        Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the workflow, nothing run;
        `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk or a journal write gave up.
        """
        ...
```

Create `unlit/modules/runs/application/ports/run_records.py`:

```python
from typing import Protocol

from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


class RunRecords(Protocol):
    """The writes `runs` makes to the records of the run it is driving."""

    def record_story(self, story: StoryRun) -> None:
        """Insert or update the row of `story` in the run."""
        ...

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        """Insert or update the row of `subtask` under the story `story_id`."""
        ...
```

Create `tests/fakes/fake_subtask_walker.py`:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd


class FakeSubtaskWalker:
    """`SubtaskWalker` answering each walk with the next of `ends`, raising it when it is an exception.

    Each call first appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop,
    resume_from)` to `journal` (the list given, kept as that very object, else a new list). A walk past the last end
    raises `LookupError`, a bug of the test.
    """

    def __init__(self, ends: Sequence[WalkEnd | Exception] = (), journal: list[tuple] | None = None) -> None:
        self.ends = list(ends)
        self.journal: list[tuple] = journal if journal is not None else []
        self.walked = 0

    def walk_integrate(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: object | None,
    ) -> WalkEnd:
        self.journal.append(("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop, resume_from))
        self.walked += 1
        if self.walked > len(self.ends):
            raise LookupError(f"no walk end scripted for walk {self.walked}")
        end = self.ends[self.walked - 1]
        if isinstance(end, Exception):
            raise end
        return end
```

Create `tests/fakes/fake_run_records.py`:

```python
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_story", story)` or `("record_subtask", story_id, subtask)` to
    `journal`, the list given, kept as that very object, else a new list."""

    def __init__(self, journal: list[tuple] | None = None) -> None:
        self.journal: list[tuple] = journal if journal is not None else []

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))
```

- [ ] **Step 4: Run the port tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/ports/`
Expected: all pass. (Do not run `xarch` yet: the two ports are `dead-code` until Step 7.)

- [ ] **Step 5: Write the failing service test**

Run `uv run xarch where tests/modules/runs/application/services/test_bases_service.py` (integration tier). Create it:

```python
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.domain.bases import BaseResult
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    CheckpointMismatchError,
    SubtaskWalkError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd

REPO = Path("/w/repo")
BRANCH = "m7/base-s9"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("s1", "s2"))
WT = Path("/w/repo/.claude/worktrees/m7/base-s9")
A, B, C = "m7/a", "m7/b", "m7/c"
SHA = "c0ffee" + "0" * 34
SHA_B = "b" * 40
SHA_X = "e" * 40
STORY = "s9"
SUITE = ("uv run pytest",)
STOP = StopSignal()
CHECKPOINT = "checkpoint 7 of base-s9"
RESUMED = "the tip it was resolving"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
HELD = TipMerge(conflict=False, files=(), already_merged=True)
CONFLICT = TipMerge(conflict=True, files=("src/app.py", "README.md"), already_merged=False)
CONFLICT_C = TipMerge(conflict=True, files=("docs/c.md",), already_merged=False)
DONE = WalkEnd("done")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
LEFT = f"The branch and worktree are left as they are in {WT}"
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it "
    f"-- resolve the conflict and commit in {WT} -- then relaunch."
)
NO_RESOLVER = (
    f"conflict merging m7/b into the merged base m7/base-s9 (src/app.py, README.md): no resolver is available, so the merge"
    f" is left in progress in {WT} for a human"
)
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
SUBTASK = SubtaskRun(card_id="base-s9", branch=BRANCH, base_branch=A, status="started", worktree_path=WT)
STORY_RECORDED = ("record_story", BASES)
SUBTASK_RECORDED = ("record_subtask", "bases", SUBTASK)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")


@dataclass(frozen=True)
class Given:
    """The fakes' scripts, and whether `BasesService` is given a walker and records."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {B: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    refs: Mapping[str, bool] = field(default_factory=lambda: {A: True, B: True, C: True, SHA: True})
    resolved: Mapping[str, str | None | Exception] = field(default_factory=dict)
    ensured: Exception | None = None
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")
    walker: bool = True
    records: bool = True


def when(**changes: object) -> dict[str, object]:
    """The arguments of `build`: tips `A`, `B` of `ROOT` in `REPO`, `SUITE` as a list, no opt-out, story `STORY`, stop
    `STOP`, no checkpoint; `changes` applied."""
    arguments: dict[str, object] = {
        "root": ROOT, "tips": (A, B), "repo_dir": REPO, "commands": list(SUITE), "allow_no_verification": False,
        "story_id": STORY, "stop": STOP, "resume_from": None,
    }
    return arguments | changes


def refs(*tips: str) -> list[tuple]:
    return [("ref_exists", REPO, tip) for tip in tips]


def ensure(base: str = A) -> tuple:
    return ("ensure_worktree", BRANCH, base, WT, REPO)


def merge(tip: str, base: str = A) -> tuple:
    return ("merge_tip", REPO, WT, BRANCH, base, tip)


def verify(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    return ("verify_suite", WT, commands, allow)


def commit(tip: str) -> tuple:
    return ("resolve_ref", WT, f"{tip}^{{commit}}")


def walk(tip: str, files: Sequence[str] = (), resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", SUBTASK, REPO, SUITE, context, STOP, resume_from)


def failed(detail: str, stopped: bool = False) -> tuple:
    return ("BaseFailed", detail, stopped)


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message, None)


CUT = [*refs(A, B), ensure()]


def built(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(
        refs=given.refs, resolved=given.resolved, ensured=given.ensured, merges=given.merges, verdict=given.verdict,
        journal=journal,
    )
    walker = FakeSubtaskWalker(given.ends, journal) if given.walker else None
    records = FakeRunRecords(journal) if given.records else None
    try:
        outcome: object = BasesService(steps, walker, records).build(**arguments)
    except BaseFailed as error:
        outcome = failed(error.detail, error.stopped)
    except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
        outcome = (type(error).__name__, str(error), None)
    return outcome, journal


ROWS = [
    pytest.param(Given(walker=False, records=False), when(), BaseResult(BRANCH, (B,), (), ()), [*CUT, merge(B), verify()],
                 id="two clean tips merge into the base"),
    pytest.param(Given(merges={B: HELD}), when(), BaseResult(BRANCH, (), (B,), ()), [*CUT, merge(B), verify()],
                 id="a tip the base already holds is already merged"),
    pytest.param(Given(merges={A: HELD}), when(tips=(B, A)), BaseResult(BRANCH, (), (A,), ()),
                 [*refs(B, A), ensure(B), merge(A, B), verify()], id="a later tip inside the first is already merged"),
    pytest.param(Given(merges={SHA: CLEAN}), when(tips=(A, SHA)), BaseResult(BRANCH, (SHA,), (), ()),
                 [*refs(A, SHA), ensure(), merge(SHA), verify()], id="a tip given as a sha is reported as given"),
    pytest.param(Given(refs={A: True, B: False}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/b does not exist in /w/repo"), refs(A, B),
                 id="a missing later tip fails before anything is cut"),
    pytest.param(Given(refs={A: False, B: True}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/a does not exist in /w/repo"), refs(A, B),
                 id="a missing first tip fails before anything is cut"),
    pytest.param(Given(refs={A: False, B: False}), when(),
                 failed("cannot build the merged base m7/base-s9: blocker tip m7/a, m7/b does not exist in /w/repo"),
                 refs(A, B), id="two missing tips are both named"),
    pytest.param(Given(), when(tips=()),
                 raised(ValueError, "bases.build needs at least one blocker tip to build m7/base-s9, got none"), [],
                 id="no tips is refused before any port"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), [],
                 id="a relative repository is refused before any port"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[DONE]), when(), BaseResult(BRANCH, (B,), (), (B,)),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files), verify()],
                 id="a conflict is resolved by the integrate resolver"),
    pytest.param(Given(), when(), BaseResult(BRANCH, (B,), (), ()), [*CUT, merge(B), verify()],
                 id="a clean build records and walks nothing"),
    pytest.param(Given(merges={B: CONFLICT, C: CONFLICT_C}, ends=[DONE, DONE]), when(tips=(A, B, C)),
                 BaseResult(BRANCH, (B, C), (), (B, C)),
                 [*refs(A, B, C), ensure(), merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files), merge(C),
                  SUBTASK_RECORDED, walk(C, CONFLICT_C.files), verify()],
                 id="two conflicts are each resolved under one card"),
    pytest.param(Given(merges={B: CONFLICT}, walker=False), when(), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without a walker fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, records=False), when(), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without records fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}), when(story_id=None), failed(NO_RESOLVER), [*CUT, merge(B)],
                 id="a conflict without a story id fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "the resolver gave up")]), when(),
                 failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'resolve' ended"
                        f" escalated (the resolver gave up). {LEFT}; a human must finish the merge there, then relaunch."),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="an escalated resolver fails the base"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("stopped", None, "stopped before verify")]), when(),
                 failed(f"the resolver merging m7/b into the merged base m7/base-s9 was stopped (stopped before verify). {LEFT},"
                        " with a parked checkpoint to continue from.", True),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="a stopped resolver parks the base"),
    pytest.param(Given(merges={B: UnfinishedMergeError(str(WT), UNFINISHED)}), when(),
                 failed(f"cannot build the merged base m7/base-s9: {UNFINISHED}"), [*CUT, merge(B)],
                 id="an unfinished merge fails for a human"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[WalkEnd("escalated", "verify", RED)]), when(),
                 failed(f"the resolver did not finish merging m7/b into the merged base m7/base-s9: phase 'verify' ended"
                        f" escalated ({RED}). {LEFT}; a human must finish the merge there, then relaunch."),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="an escalation at the resolver's verify fails the base"),
    pytest.param(Given(verdict=SuiteVerdict("missing", "no suite was given")), when(commands=[]),
                 failed("the merged base m7/base-s9 has no verification: no suite was given"), [*CUT, merge(B), verify(())],
                 id="a missing suite fails the base"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), BaseResult(BRANCH, (B,), (), ()),
                 [*CUT, merge(B), verify((), True)], id="an empty suite allowed to skip builds the base"),
    pytest.param(Given(verdict=SuiteVerdict("failed", RED)), when(),
                 failed(f"the merged base m7/base-s9 failed its verification in {WT}: {RED}"), [*CUT, merge(B), verify()],
                 id="a failing suite fails the base naming the worktree"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": None}), when(resume_from=CHECKPOINT),
                 BaseResult(BRANCH, (), (B,), ()),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B), verify()],
                 id="a resume parked after its merge counts the tip already merged"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": SHA_B, "m7/b^{commit}": SHA_B}),
                 when(resume_from=CHECKPOINT), BaseResult(BRANCH, (B,), (), (B,)),
                 [*CUT, HEAD, commit(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, (), CHECKPOINT), merge(B), verify()],
                 id="a resume mid-merge counts the tip merged and resolved"),
    pytest.param(Given(walker=False), when(resume_from=CHECKPOINT),
                 failed("cannot continue the resolver of the merged base m7/base-s9: continuing it needs a store, a story id"
                        f" and a runner factory; the worktree is left as it is in {WT}"),
                 CUT, id="a resume without a resolver fails for a human"),
    pytest.param(Given(merges={B: HELD}, ends=[DONE], resolved={"MERGE_HEAD": SHA_X, "m7/b^{commit}": SHA_B}),
                 when(resume_from=CHECKPOINT), BaseResult(BRANCH, (), (B,), ()),
                 [*CUT, HEAD, commit(B), STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B), verify()],
                 id="a resume naming no tip walks under the generic label"),
    pytest.param(Given(merges={B: WorkflowStepError("git merge exited 128")}), when(),
                 raised(WorkflowStepError, "git merge exited 128"), [*CUT, merge(B)],
                 id="a workflow step error propagates"),
    pytest.param(Given(merges={B: CONFLICT}, ends=[SubtaskWalkError("a journal write gave up")]), when(),
                 raised(SubtaskWalkError, "a journal write gave up"),
                 [*CUT, merge(B), STORY_RECORDED, SUBTASK_RECORDED, walk(B, CONFLICT.files)],
                 id="a subtask walk error propagates"),
    pytest.param(Given(ends=[CheckpointMismatchError("saved under another digest")], resolved={"MERGE_HEAD": None}),
                 when(resume_from=CHECKPOINT), raised(CheckpointMismatchError, "saved under another digest"),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT)],
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(resolved={"MERGE_HEAD": SHA_B, "m7/b^{commit}": None}), when(resume_from=CHECKPOINT),
                 raised(WorkflowStepError, f"m7/b does not name a commit in {WT}"), [*CUT, HEAD, commit(B)],
                 id="a resumed tip that names no commit is a workflow step error"),
    pytest.param(Given(merges={B: HELD, C: CONFLICT_C}, ends=[DONE, DONE], resolved={"MERGE_HEAD": None}),
                 when(tips=(A, B, C), resume_from=CHECKPOINT), BaseResult(BRANCH, (C,), (B,), (C,)),
                 [*refs(A, B, C), ensure(), HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT), merge(B),
                  merge(C), SUBTASK_RECORDED, walk(C, CONFLICT_C.files), verify()],
                 id="a conflict after a resume records the story once"),
    pytest.param(Given(ensured=WorkflowStepError("the git lock of /w/repo is held by another holder")), when(),
                 raised(WorkflowStepError, "the git lock of /w/repo is held by another holder"), CUT,
                 id="a failed ensure propagates and merges nothing"),
    pytest.param(Given(ends=[WalkEnd("stopped", None, "stopped before verify")], resolved={"MERGE_HEAD": None}),
                 when(resume_from=CHECKPOINT),
                 failed(f"the resolver merging the tip it was resolving into the merged base m7/base-s9 was stopped (stopped"
                        f" before verify). {LEFT}, with a parked checkpoint to continue from.", True),
                 [*CUT, HEAD, STORY_RECORDED, SUBTASK_RECORDED, walk(RESUMED, (), CHECKPOINT)],
                 id="a stopped resumed resolver parks the base under the generic label"),
    pytest.param(Given(verdict=ValueError(f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}")),
                 when(), raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 [*CUT, merge(B), verify()], id="a refused verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, journal", ROWS)
def test_build(given, when, then, journal):
    assert built(given, when) == (then, journal)


def test_an_unfinished_merge_is_chained_to_the_failure():
    unfinished = UnfinishedMergeError(str(WT), UNFINISHED)
    service = BasesService(FakeWorkflowSteps(refs={A: True, B: True}, merges={B: unfinished}))
    with pytest.raises(BaseFailed) as caught:
        service.build(**when())
    assert (caught.value.__cause__, caught.value.stopped) == (unfinished, False)


def test_two_bases_in_one_run_record_the_same_bases_story():
    journal: list[tuple] = []
    steps = FakeWorkflowSteps(refs={A: True, B: True}, merges={B: CONFLICT})
    service = BasesService(steps, FakeSubtaskWalker([DONE, DONE]), FakeRunRecords(journal))
    service.build(**when())
    service.build(**when(story_id="s10"))
    assert journal == [
        STORY_RECORDED, SUBTASK_RECORDED,
        STORY_RECORDED, ("record_subtask", "bases", SUBTASK.model_copy(update={"card_id": "base-s10"})),
    ]
```

Note for the implementer: the test parameter named `when` shadows the module function `when` inside `test_build`
only; the rows are built at import time, before that, so this is fine. `STOP` is one `StopSignal` instance and
`CHECKPOINT` an opaque string: both are compared by `==` in the journal, so the service must pass them through
untouched.

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_bases_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.bases_service'`.

- [ ] **Step 7: Write the service**

Create `unlit/modules/runs/application/services/bases_service.py`:

```python
from collections.abc import Sequence
from functools import partial
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.merged_base import (
    MERGE_HEAD,
    RESUMED_LABEL,
    bases_story,
    commit_of,
    is_already_merged,
    missing_tips_detail,
    no_resolver_detail,
    no_resume_resolver_detail,
    no_tips_message,
    not_a_commit_message,
    resolver_context,
    resolver_subtask,
    unfinished_merge_detail,
    verdict_failure,
    walk_failure,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.bases import BASES_STORY_ID, BaseResult
from unlit.modules.runs.domain.errors import BaseFailed, UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.stack import RootPlan

Resolver = tuple[SubtaskWalker, RunRecords, str]


class BasesService:
    """Builds a multi-blocker story's merged base branch through the workflow, handing a conflicting tip to the
    `integrate` resolver when a walker, the run's records and a story id are all given."""

    def __init__(self, steps: WorkflowSteps, walker: SubtaskWalker | None = None, records: RunRecords | None = None) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records

    def build(
        self,
        root: RootPlan,
        tips: Sequence[str],
        *,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        story_id: str | None,
        stop: StopSignal | None,
        resume_from: object | None = None,
    ) -> BaseResult:
        """Cut `root.branch` from `tips[0]` in its worktree under `repo_dir`, merge every other tip into it in order,
        verify it once, and report what was merged.

        `tips` empty, or `repo_dir` relative, raises `ValueError` before any step. A tip that does not exist fails the
        base (`BaseFailed`, every missing tip named) before anything is cut. An existing branch or worktree is reused,
        and a tip already inside the base is reported `already_merged`, so a relaunch re-merges nothing. A conflicting
        tip is walked through the `integrate` resolver under the story `bases` (recorded once per build, before the
        first walk) and the subtask `base-<story_id>` (recorded before every walk); without a resolver it fails the base
        with the merge left in progress for a person. A resolver that does not finish fails the base; one stopped
        parks it (`BaseFailed` with `stopped` true). An earlier unfinished merge fails the base. `resume_from`
        continues the resolver from that checkpoint first, before any tip is merged; its tip is the one `MERGE_HEAD`
        names, which counts as `merged` and `resolved`. A suite that is missing or fails fails the base. Any other
        error a step raises propagates untouched. Nothing is pushed; every git write is `ensure_worktree`'s or
        `merge_tip`'s.
        """
        tips = tuple(tips)
        branch = root.branch
        if not tips:
            raise ValueError(no_tips_message(branch))
        worktree = worktree_for(repo_dir, branch)
        suite = tuple(commands)
        missing = [tip for tip in tips if not self._steps.ref_exists(repo_dir, tip)]
        if missing:
            raise BaseFailed(missing_tips_detail(branch, missing, repo_dir))
        self._steps.ensure_worktree(branch, tips[0], worktree, repo_dir)
        resolver = self._resolver(story_id)
        resolve = partial(
            self._resolve, branch=branch, base=tips[0], worktree=worktree, repo_dir=repo_dir, commands=suite,
            allow_no_verification=allow_no_verification, stop=stop,
        )
        merged: list[str] = []
        already_merged: list[str] = []
        resolved: list[str] = []
        story_recorded = False
        if resume_from is not None:
            if resolver is None:
                raise BaseFailed(no_resume_resolver_detail(branch, worktree))
            resumed = self._resumed_tip(worktree, tips[1:])
            _, records, _ = resolver
            records.record_story(bases_story())
            story_recorded = True
            resolve(resolver, tip=RESUMED_LABEL if resumed is None else resumed, files=(), resume_from=resume_from)
            if resumed is not None:
                resolved.append(resumed)
        for tip in tips[1:]:
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, tips[0], tip)
            except UnfinishedMergeError as error:
                raise BaseFailed(unfinished_merge_detail(branch, str(error))) from error
            if merge.conflict:
                if resolver is None:
                    raise BaseFailed(no_resolver_detail(tip, branch, merge.files, worktree))
                if not story_recorded:
                    _, records, _ = resolver
                    records.record_story(bases_story())
                    story_recorded = True
                resolve(resolver, tip=tip, files=merge.files, resume_from=None)
                resolved.append(tip)
            (already_merged if is_already_merged(merge, tip, resolved) else merged).append(tip)
        failure = verdict_failure(branch, worktree, self._steps.verify_suite(worktree, suite, allow_no_verification))
        if failure is not None:
            raise failure
        return BaseResult(branch, tuple(merged), tuple(already_merged), tuple(resolved))

    def _resolver(self, story_id: str | None) -> Resolver | None:
        if self._walker is None or self._records is None or story_id is None:
            return None
        return self._walker, self._records, story_id

    def _resumed_tip(self, worktree: Path, later_tips: Sequence[str]) -> str | None:
        head = self._steps.resolve_ref(worktree, MERGE_HEAD)
        if head is None:
            return None
        for tip in later_tips:
            sha = self._steps.resolve_ref(worktree, commit_of(tip))
            if sha is None:
                raise WorkflowStepError(not_a_commit_message(tip, worktree))
            if sha == head:
                return tip
        return None

    def _resolve(
        self,
        resolver: Resolver,
        *,
        tip: str,
        files: Sequence[str],
        resume_from: object | None,
        branch: str,
        base: str,
        worktree: Path,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal | None,
    ) -> None:
        walker, records, story_id = resolver
        subtask = resolver_subtask(story_id, branch, base, worktree)
        records.record_subtask(BASES_STORY_ID, subtask)
        end = walker.walk_integrate(
            story_id=BASES_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=commands,
            extra_context=resolver_context(tip, files, commands, allow_no_verification), stop=stop, resume_from=resume_from,
        )
        failure = walk_failure(tip, branch, worktree, end)
        if failure is not None:
            raise failure
```

- [ ] **Step 8: Run the service test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/services/test_bases_service.py`
Expected: 36 passed (34 `test_build` rows and the two standalone tests).

- [ ] **Step 9: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` reports a `strict:` finding on `bases_service.py`, follow its `fix:` line; if it
refuses a port or a value as unused even though `BasesService` names it, stop and report it (spec §9).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_walker.py unlit/modules/runs/application/ports/run_records.py \
  unlit/modules/runs/application/services/bases_service.py tests/fakes/fake_subtask_walker.py tests/fakes/fake_run_records.py \
  tests/modules/runs/application/ports/test_subtask_walker.py tests/modules/runs/application/ports/test_run_records.py \
  tests/modules/runs/application/services/test_bases_service.py
git commit -m "feat(runs): BasesService.build over WorkflowSteps, SubtaskWalker and RunRecords"
```

---

### Task 4: `workflow`'s `VerifySuite` use case

**Files:**
- Modify: `unlit/modules/workflow/contract/commands.py` (append after `MeasureMerge`, line 101)
- Modify: `unlit/modules/workflow/contract/results.py` (append after `MeasureMergeResult`, line 155)
- Modify: `unlit/modules/workflow/contract/__init__.py` (imports and `__all__`)
- Create: `unlit/modules/workflow/application/services/suite_verdict_service.py`
- Modify: `unlit/modules/workflow/application/controller.py` (imports, `__init__` lines 46-60, append `verify_suite`)
- Modify: `tests/modules/workflow/application/helpers.py` (imports, `walk_parts` lines 102-162)
- Modify: `tests/modules/workflow/walk_rig.py` (imports, `controller` lines 480-486)
- Test: `tests/modules/workflow/application/test_verify_suite.py`

**Interfaces:**
- Consumes: `VerifyService.run_suite(commands, worktree)` (`unlit/modules/workflow/application/services/verify.py`),
  `verification_gate(suite_cmds, allow_no_verification, caller_provided)` and `verification_passed_gate(result)`
  (`unlit/modules/workflow/application/logic/gates.py`), `VerifyError` (`unlit/modules/workflow/domain/errors.py`),
  `StepRefused` (existing result).
- Produces: `VerifySuite(worktree: Path, commands: tuple[str, ...], allow_no_verification: bool)`; `SuiteVerified()`,
  `SuiteMissing(detail: str)`, `SuiteFailed(detail: str)`, `SuiteUnrunnable(message: str)`, `VerifySuiteResult`;
  `SuiteVerdictService(verify: VerifyService).judge(worktree, commands, allow_no_verification)`;
  `WorkflowController(..., suite: SuiteVerdictService)` keyword argument; `WorkflowController.verify_suite(cmd) ->
  VerifySuiteResult`; `walk_parts(..., runner: FakeCommandRunner | None = None)`.

- [ ] **Step 1: Write the failing controller test**

Run `uv run xarch where tests/modules/workflow/application/test_verify_suite.py` (integration tier, through the
controller). Create it:

```python
"""Integration: a verification suite judged in a worktree, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import (
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    VerifySuite,
)
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
CALLER_EMPTY = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)

ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(Path(WT), ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], WT), (["pytest"], WT)], id="a green suite is verified"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(Path(WT), ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], WT), (["pytest"], WT)],
                 id="a red command fails with the suite's detail"),
    pytest.param([(["pytest"], RED)], VerifySuite(Path(WT), ("pytest",), True),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["pytest"], WT)],
                 id="an opt-out does not skip a given suite"),
    pytest.param([], VerifySuite(Path(WT), (), False), SuiteMissing(CALLER_EMPTY), [],
                 id="an empty suite not allowed is missing and runs nothing"),
    pytest.param([], VerifySuite(Path(WT), (), True), SuiteVerified(), [],
                 id="an empty suite allowed is verified and runs nothing"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope"))],
                 VerifySuite(Path(WT), ("nope",), False),
                 SuiteUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], WT)], id="a command that cannot start is unrunnable naming it"),
    pytest.param([], VerifySuite(Path("/case/missing"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('/case/missing')"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], VerifySuite(Path("wt"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
]


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_verify_suite(given, when, then, ran):
    runner = FakeCommandRunner(given, directories=[WT])

    result = walk_parts(runner=runner).controller.verify_suite(when)

    assert (result, [(argv, cwd) for argv, cwd, _env in runner.calls]) == (then, ran)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py`
Expected: collection error, `ImportError: cannot import name 'SuiteFailed' from 'unlit.modules.workflow.contract'`.

- [ ] **Step 3: Add the command and the results**

Append to `unlit/modules/workflow/contract/commands.py`:

```python


@dataclass(frozen=True)
class VerifySuite:
    """Judge the verification suite `commands` in `worktree`, an existing absolute folder: an empty suite is judged
    before anything runs and is skipped only when `allow_no_verification`; otherwise each command runs in order, stopping
    at the first that fails."""

    worktree: Path
    commands: tuple[str, ...]
    allow_no_verification: bool
```

Append to `unlit/modules/workflow/contract/results.py`:

```python


@dataclass(frozen=True)
class SuiteVerified:
    """Every command of the suite passed, or the suite was empty and allowed to be skipped."""


@dataclass(frozen=True)
class SuiteMissing:
    """The suite was empty and not allowed to be skipped, so nothing ran; `detail` says what to do about it."""

    detail: str


@dataclass(frozen=True)
class SuiteFailed:
    """A command of the suite failed and no later one ran; `detail` names it and why."""

    detail: str


@dataclass(frozen=True)
class SuiteUnrunnable:
    """A command of the suite could not be started; `message` names it and its arguments."""

    message: str


VerifySuiteResult = SuiteVerified | SuiteMissing | SuiteFailed | SuiteUnrunnable | StepRefused
"""What judging a verification suite answers."""
```

In `unlit/modules/workflow/contract/__init__.py`: add `VerifySuite,` to the `commands` import (after `RunGit,`, before
`WalkSubtask,`), add `SuiteFailed, SuiteMissing, SuiteUnrunnable, SuiteVerified,` (after `SubtaskWalked,`) and
`VerifySuiteResult,` (after `TipMerged,`) to the `results` import, keeping each list sorted as `ruff`'s `I` rule wants,
and append to `__all__`, after `"MeasureMergeResult",`:

```python
    "VerifySuite",
    "SuiteVerified",
    "SuiteMissing",
    "SuiteFailed",
    "SuiteUnrunnable",
    "VerifySuiteResult",
```

- [ ] **Step 4: Add the service**

Run `uv run xarch where unlit/modules/workflow/application/services/suite_verdict_service.py`. Create it:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.gates import verification_gate, verification_passed_gate
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.contract import SuiteFailed, SuiteMissing, SuiteVerified


class SuiteVerdictService:
    """Judges a verification suite in a worktree."""

    def __init__(self, verify: VerifyService) -> None:
        self._verify = verify

    def judge(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool
    ) -> SuiteVerified | SuiteMissing | SuiteFailed:
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs:
        `SuiteMissing` with the gate's detail unless `allow_no_verification`, else `SuiteVerified`. Otherwise the
        commands run in `worktree` in order, stopping at the first that fails: `SuiteVerified` when all pass, else
        `SuiteFailed` with the suite's detail. A `worktree` that is not an existing absolute folder, or malformed
        commands, raise `ValueError` before anything runs; a command that cannot start raises `VerifyError`.
        """
        missing = verification_gate(list(commands), bool(allow_no_verification), True)
        if missing is not None:
            return SuiteMissing(missing["detail"])
        if not commands:
            return SuiteVerified()
        verdict = verification_passed_gate(self._verify.run_suite(list(commands), worktree))
        if verdict is None:
            return SuiteVerified()
        return SuiteFailed(verdict["detail"])
```

- [ ] **Step 5: Add the controller method**

In `unlit/modules/workflow/application/controller.py`:

1. Add `from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService` after the
   `repository_git_service` import (line 3).
2. In the `unlit.modules.workflow.contract` import, add `SuiteUnrunnable,`, `VerifySuite,` and `VerifySuiteResult,` in
   sorted position (after `SubtaskWalked,`; after `TipMerged,`; `VerifySuiteResult` right after `VerifySuite`).
3. In the `unlit.modules.workflow.domain.errors` import, add `VerifyError,` after `RepositoryLockTimeoutError,`.
4. Replace `__init__` with:

```python
    def __init__(
        self,
        walk: WalkService,
        *,
        worktree: WorktreeService,
        integrate: IntegrateService,
        merge_gate: MergeGateService,
        repository: RepositoryGitService,
        suite: SuiteVerdictService,
    ) -> None:
        self._walk = walk
        self._worktree = worktree
        self._integrate = integrate
        self._merge_gate = merge_gate
        self._repository = repository
        self._suite = suite
```

5. Append the method at the end of the class:

```python

    def verify_suite(self, cmd: VerifySuite) -> VerifySuiteResult:
        """Judge the verification suite `commands` in `worktree`, as `SuiteVerdictService.judge` does.

        `SuiteVerified` when every command passed, or the suite was empty and `allow_no_verification` is true: nothing
        ran for an empty suite. `SuiteMissing` with the verification gate's detail when the suite was empty and not
        allowed to be skipped: nothing ran. `SuiteFailed` with the suite's detail when a command failed: no later
        command ran. `SuiteUnrunnable` naming the command when one could not start. `StepRefused` with the message when
        `worktree` is not an existing absolute folder or the commands are malformed: nothing ran. Any other exception
        propagates."""
        try:
            return self._suite.judge(cmd.worktree, cmd.commands, cmd.allow_no_verification)
        except ValueError as error:
            return StepRefused(str(error))
        except VerifyError as error:
            return SuiteUnrunnable(str(error))
```

- [ ] **Step 6: Pass the service in the two test builders**

In `tests/modules/workflow/application/helpers.py`:

1. Add imports, sorted: `from tests.fakes.fake_command_runner import FakeCommandRunner` (after the `fake_clock` import),
   `from tests.fakes.fake_suite_logs import FakeSuiteLogs` (after the `fake_subtask_engine` import),
   `from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService` (after the
   `step_runner` import) and `from unlit.modules.workflow.application.services.verify import VerifyService` (after
   `suite_verdict_service`).
2. Change `walk_parts`'s signature to:

```python
def walk_parts(
    engine: FakeSubtaskEngine | None = None,
    git: FakeGitPort | None = None,
    files: FakeFiles | None = None,
    lock: FakeRepositoryLock | None = None,
    runner: FakeCommandRunner | None = None,
) -> Walk:
```

3. In its docstring, after "`lock` by default journals into a list of its own and is never busy.", add the sentence
   "`runner` by default answers nothing (any command is a test bug) and knows no folder; the suite's logs are never
   written."
4. Add `runner = FakeCommandRunner() if runner is None else runner` after the `lock = ...` line.
5. Replace the `controller = WorkflowController(...)` call with:

```python
    controller = WorkflowController(
        service,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=MergeGateService(git, files),
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(VerifyService(runner, FakeSuiteLogs())),
    )
```

In `tests/modules/workflow/walk_rig.py`: add `from unlit.modules.workflow.application.services.suite_verdict_service
import SuiteVerdictService` after the `step_runner` import (line 68), and replace the `return WorkflowController(...)`
call in `controller` (lines 480-486) with:

```python
        return WorkflowController(
            service,
            worktree=worktree,
            integrate=IntegrateService(self.git, worktree),
            merge_gate=MergeGateService(self.git, self.files),
            repository=RepositoryGitService(self.git, lock),
            suite=SuiteVerdictService(VerifyService(self.runner, self.logs)),
        )
```

Check with `grep -rn "WorkflowController(" unlit tests` that these two are the only builders (no
`unlit/bootstrap/` builds it yet). After editing imports in this task, run `uv run ruff check --fix` once so the `I` rule
puts every new name in its sorted place; then read the diff to confirm only import order changed.

- [ ] **Step 7: Run the test and the gates**

Run: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py` — expected: 8 passed.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict` — expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py unlit/modules/workflow/application/services/suite_verdict_service.py \
  unlit/modules/workflow/application/controller.py tests/modules/workflow/application/helpers.py \
  tests/modules/workflow/walk_rig.py tests/modules/workflow/application/test_verify_suite.py
git commit -m "feat(workflow): VerifySuite, a verification suite judged in a worktree"
```

---

### Task 5: The test map of `am`'s `tests/test_bases.py`

**Files:**
- Create: `docs/project/engine-test-map/test_bases.md`
- Modify: `docs/project/engine-test-map/README.md` (the milestone-5 workflow list, after line 1297)

**Interfaces:**
- Consumes: every test name of Tasks 1-4.
- Produces: nothing code reads; `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` check it.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_bases.md`:

````markdown
# Test map: `am` `tests/test_bases.py`

Source: `am` at `74cc2a0`, `tests/test_bases.py` (38 tests), which tests `src/agent_manager/bases.py`. Card `b97774ca`.

Abbreviations: `BS` is `tests/modules/runs/application/services/test_bases_service.py`, `MB` is
`tests/modules/runs/application/logic/test_merged_base.py`, `DB` is `tests/modules/runs/domain/test_bases.py`, `DS` is
`tests/modules/runs/domain/test_steps.py`, `DE` is `tests/modules/runs/domain/test_errors.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `SW` is
`tests/modules/runs/application/ports/test_subtask_walker.py`, `RR` is
`tests/modules/runs/application/ports/test_run_records.py`, `VS` is
`tests/modules/workflow/application/test_verify_suite.py`.

## Findings

1. No adapter carries `WorkflowSteps`, `SubtaskWalker` or `RunRecords` to `workflow`'s and `runstore`'s controllers,
   and `runstore`'s contract has no `RecordStory`: each would close the import cycle of
   [test_runs.md](test_runs.md#findings) Finding 4, which `xarch check --strict` refuses. `BasesService` is reached only
   with fakes. Milestone 5, the maintainer's call.
2. `bases` over real git (two tips merged, a relaunch re-merging nothing, a removed or `rm -rf`'d worktree re-added, a
   sha tip, a conflict left in progress then resolved, a resumed resolver) is proved here as the calls `bases` makes and
   the answers it reads. That git answers as scripted is proved by `workflow`'s `test_ensure_worktree`,
   `test_merge_tip`, `test_check_ref` and `test_run_git` tables and by the `git`-tier
   `test_git_cli.py::test_what_each_ensure_command_does_to_a_repository` and
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`; end to end, by the replay.
   Milestone 5 (the replay, story S9).
3. That the resolver's story, subtask and phases land in a real store in the order story, subtask, phase, with a
   `done`, `parked` or `escalated` checkpoint, and that two bases in one run leave one `bases` story: the order of the
   calls is proved here (`BS::test_build`, `BS::test_two_bases_in_one_run_record_the_same_bases_story`), the store's
   upsert and the walk's journal by `runstore` and `workflow`; together they need the `RunRecords` and `SubtaskWalker`
   adapters of Finding 1. Milestone 5, the maintainer's call.
4. `build` is synchronous; running it off the event loop, and the two `am` tests that check every git and verify call
   runs off the loop thread, are the merged-base lane's. Closed by card `06229e10`.
5. `build` takes no `run_id` and has no fallback to the store's id: the walker is bound to its run. None, by design.
6. The resume refusal keeps `am`'s words "needs a store, a story id and a runner factory", though `unlit` has no
   runner factory: changing a text a person sees is a deviation the maintainer has not asked for. Milestone 5, the
   maintainer's call.

## Where each name went

| `am` name (`am:bases.py` line) | `unlit` place | Why |
|---|---|---|
| `BASES_STORY_ID` (46), `BASES_STORY_TITLE` (49), `BaseResult` (72) | `unlit/modules/runs/domain/bases.py` | values of the merged base; the lists are tuples |
| `BaseFailed` (86) | `unlit/modules/runs/domain/errors.py` | the merged base's failure, still an exception |
| `resolver_card_id` (52), `_bases_story` (61), `_resolver_detail` (213), `_stopped_detail` (225), `_resolver_failure` (236), the texts of `_missing_tips` and `build` (289, 302, 341, 347), `_verify`'s texts (144, 151) | `unlit/modules/runs/application/logic/merged_base.py` (`resolver_card_id`, `bases_story`, `resolver_detail`, `stopped_detail`, `walk_failure`, `missing_tips_detail`, `no_resume_resolver_detail`, `unfinished_merge_detail`, `no_resolver_detail`, `verdict_failure`) | every sentence and pure decision is a rule |
| `_missing_tips` (99) | `BasesService.build` over `WorkflowSteps.ref_exists` | git runs only through `workflow` (`CheckRef`) |
| `_in_progress_tip` (108) | `BasesService` over `WorkflowSteps.resolve_ref` | git runs only through `workflow` (`RunGit`); the worktree is not checked first (spec D4) |
| `_resolve_conflict` (156) | `BasesService` over `RunRecords.record_subtask` and `SubtaskWalker.walk_integrate`; its context is `resolver_context`, its subtask `resolver_subtask` | the walk is `workflow`'s, the records `runstore`'s, each behind a port (Finding 1) |
| `build` (247) | `BasesService.build` (`unlit/modules/runs/application/services/bases_service.py`) | synchronous (Finding 4), no `run_id` (Finding 5) |
| `_verify` (132), its judgment | `workflow`'s `VerifySuite` over `SuiteVerdictService.judge`, reached by `WorkflowSteps.verify_suite` | the suite runs in `workflow` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_result_and_failure_shapes_are_the_plans:177` | reshaped | `DB::test_a_base_result_keeps_its_fields_in_order_and_is_frozen`, `DE::test_a_failed_base_keeps_its_detail_and_whether_it_was_stopped` | the lists are tuples |
| `test_build_is_a_plain_coroutine_that_does_not_import_grafo:193` | left | — | `build` is synchronous; `grafo` is held out of `application/` by `xarch check --strict`; card 03.5.5.2 (Finding 4) |
| `test_two_clean_tips_merge_into_the_base:220` | reshaped | `BS::test_build` | row `two clean tips merge into the base` (Finding 2) |
| `test_building_twice_merges_nothing_the_second_time:239` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` |
| `test_a_tip_already_inside_the_other_is_already_merged:256` | reshaped | `BS::test_build` | row `a later tip inside the first is already merged` |
| `test_a_removed_base_worktree_is_re_added_and_nothing_is_re_merged:273` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` (ensure asked every build); the re-add is `workflow`'s ensure rows (Finding 2) |
| `test_an_rm_rf_base_worktree_is_re_added_and_nothing_is_re_merged:291` | reshaped | `BS::test_build` | same (Finding 2) |
| `test_a_tip_given_as_a_sha_is_merged_and_reported_as_given:317` | reshaped | `BS::test_build` | row `a tip given as a sha is reported as given` |
| `test_a_missing_tip_fails_naming_the_ref:512` | reshaped | `BS::test_build` | rows `a missing later tip fails before anything is cut`, `a missing first tip fails before anything is cut`, `two missing tips are both named` |
| `test_no_tips_is_refused_before_any_git:531` | reshaped | `BS::test_build` | row `no tips is refused before any port` |
| `test_a_conflict_is_resolved_by_the_integrate_resolver:543` | reshaped | `BS::test_build` | row `a conflict is resolved by the integrate resolver` (Finding 2) |
| `test_the_resolver_walk_is_journalled_under_the_bases_story:565` | reshaped | `BS::test_build`, `MB::test_the_bases_story_is_recorded_started_at_level_0`, `MB::test_the_resolver_subtask_is_started_on_the_base_in_its_worktree` | rows `a conflict is resolved by the integrate resolver`, `two conflicts are each resolved under one card` (Finding 3) |
| `test_a_clean_build_records_no_bases_story:595` | reshaped | `BS::test_build` | row `a clean build records and walks nothing` |
| `test_two_bases_in_one_run_share_one_bases_story:609` | reshaped | `BS::test_two_bases_in_one_run_record_the_same_bases_story` | the upsert is the store's (Finding 3) |
| `test_a_conflict_without_a_resolver_fails_for_a_human:632` | reshaped | `BS::test_build` | row `a conflict without a walker fails for a human` |
| `test_a_conflict_with_no_store_fails_for_a_human:654` | reshaped | `BS::test_build` | row `a conflict without records fails for a human` |
| `test_a_conflict_with_no_story_id_fails_for_a_human:668` | reshaped | `BS::test_build` | row `a conflict without a story id fails for a human` |
| `test_two_conflicts_in_one_base_are_each_resolved:688` | reshaped | `BS::test_build` | row `two conflicts are each resolved under one card` |
| `test_a_relaunch_after_a_resolved_conflict_dispatches_nothing:713` | reshaped | `BS::test_build` | row `a tip the base already holds is already merged` |
| `test_a_missing_run_id_falls_back_to_the_stores:733` | left | — | no `run_id` (Finding 5) |
| `test_a_resolver_that_gives_up_fails_the_base:750` | reshaped | `BS::test_build`, `MB::test_walk_failure` | row `an escalated resolver fails the base` |
| `test_a_stop_during_the_resolver_parks_it:782` | reshaped | `BS::test_build`, `MB::test_walk_failure` | row `a stopped resolver parks the base`; the stop inside the walk is `workflow`'s walk tests |
| `test_a_relaunch_after_an_escalation_does_not_re_dispatch:824` | reshaped | `BS::test_build` | row `an unfinished merge fails for a human` |
| `test_a_red_suite_after_a_resolved_conflict_fails_the_base:848` | reshaped | `BS::test_build` | row `an escalation at the resolver's verify fails the base` |
| `test_a_merge_in_progress_fails_for_a_human:873` | reshaped | `BS::test_build`, `BS::test_an_unfinished_merge_is_chained_to_the_failure` | row `an unfinished merge fails for a human` |
| `test_the_resolver_card_is_base_and_the_story_id:899` | moved | `MB::test_the_resolver_card_is_base_and_the_story_id` | |
| `test_a_resumed_resolver_parked_after_its_merge_continues_at_verify:904` | reshaped | `BS::test_build` | row `a resume parked after its merge counts the tip already merged` (Finding 2) |
| `test_a_resumed_resolver_rewound_to_its_failed_turn_finishes_the_merge:955` | reshaped | `BS::test_build` | row `a resume mid-merge counts the tip merged and resolved` (Finding 2) |
| `test_a_resumed_resolver_with_no_runner_factory_fails_for_a_human:989` | reshaped | `BS::test_build` | row `a resume without a resolver fails for a human` (Finding 6) |
| `test_a_failing_verify_fails_the_base:1014` | reshaped | `BS::test_build` | row `a failing suite fails the base naming the worktree` |
| `test_an_empty_suite_is_judged_before_running:1029` | reshaped | `BS::test_build`, `VS::test_verify_suite` | rows `a missing suite fails the base`, `an empty suite allowed to skip builds the base`; `VS` rows `an empty suite not allowed is missing and runs nothing`, `an empty suite allowed is verified and runs nothing` |
| `test_verification_runs_in_the_base_worktree:1047` | reshaped | `BS::test_build`, `VS::test_verify_suite` | row `two clean tips merge into the base`'s journal names the worktree; `VS` runs each command in the given folder |
| `test_every_git_and_verify_call_runs_off_the_event_loop_thread:1064` | left | — | `build` is synchronous; card 03.5.5.2 (Finding 4) |
| `test_git_and_verify_around_a_resolved_conflict_run_off_the_loop_thread:1098` | left | — | same (Finding 4) |
| `test_cli_imports_catches_every_spelling_of_importing_cli:1180` | left | — | a test of the test's helper; layering is held by `xarch check --strict` |
| `test_cli_imports_ignores_imports_that_are_not_cli:1194` | left | — | same |
| `test_bases_source_never_imports_cli:1198` | left | — | `runs/application/` may not import `cli/`, held by `xarch check --strict` |
| `test_importing_bases_first_loads_no_cli_and_leaves_cli_and_orchestrate_importable:1205` | left | — | no import cycle to guard; layering is held by `xarch check --strict` |

## Added

| `unlit` test | what it adds |
|---|---|
| `BS::test_build` | row `a relative repository is refused before any port` |
| `BS::test_build` | row `a workflow step error propagates` |
| `BS::test_build` | row `a subtask walk error propagates` |
| `BS::test_build` | row `a checkpoint mismatch propagates` |
| `BS::test_build` | row `a resume naming no tip walks under the generic label` |
| `BS::test_build` | row `a resumed tip that names no commit is a workflow step error` |
| `BS::test_build` | row `a conflict after a resume records the story once` |
| `BS::test_build` | row `a failed ensure propagates and merges nothing` |
| `BS::test_build` | row `a stopped resumed resolver parks the base under the generic label` |
| `BS::test_build` | row `a refused verification propagates after the merges` |
| `MB::test_the_resolver_context_names_the_tip_and_files_then_the_gate` | the resolver's binding keys and their order |
| `MB::test_the_refs_a_resume_reads` | `MERGE_HEAD`, `<tip>^{commit}` and the generic label |
| `MB::test_each_text_is_whole` | every text of the merged base, whole |
| `MB::test_verdict_failure` | the three verdicts of the suite |
| `MB::test_is_already_merged` | when a tip is reported already merged |
| `DS::test_each_step_value_is_frozen_and_compares_by_value` | `TipMerge`, `SuiteVerdict`, `WalkEnd` |
| `DS::test_the_defaults` | `SuiteVerdict`'s and `WalkEnd`'s defaults |
| `DB::test_the_bases_story_is_named_bases_and_titled_merged_bases` | the story's id and title |
| `DE::test_an_unfinished_merge_keeps_its_worktree_and_message` | `UnfinishedMergeError` |
| `DE::test_a_workflow_failure_carries_the_workflow_s_message` | `WorkflowStepError`, `SubtaskWalkError` |
| `WS::test_each_step_answers_its_script_and_journals_its_call` | the fake honours the five new steps |
| `WS::test_an_unscripted_verdict_is_verified` | the fake's default verdict |
| `WS::test_a_scripted_exception_is_raised_after_the_call_is_journalled` | the fake raises what is scripted |
| `WS::test_an_unscripted_ref_or_tip_is_a_bug_of_the_test` | an unscripted step is a `LookupError` |
| `SW::test_ends_are_answered_in_order_and_each_walk_is_journalled` | the fake honours the port |
| `SW::test_a_scripted_exception_is_raised` | the fake raises what is scripted |
| `SW::test_a_walk_past_the_last_end_is_a_bug_of_the_test` | an unscripted walk is a `LookupError` |
| `RR::test_both_writes_are_journalled_in_order_into_a_shared_journal` | the fake honours the port |
| `VS::test_verify_suite` | rows `a green suite is verified`, `a red command fails with the suite's detail`, `an opt-out does not skip a given suite`, `an empty suite not allowed is missing and runs nothing`, `an empty suite allowed is verified and runs nothing`, `a command that cannot start is unrunnable naming it`, `a worktree that does not exist is refused`, `a relative worktree is refused` |
````

- [ ] **Step 2: Add the README line**

In `docs/project/engine-test-map/README.md`, in the milestone-5 workflow list, after the line ending
`→ \`MergeTip\` over \`IntegrateService.merge_tip\`.` (line 1297) and before the `MeasureMerge` entry, insert:

```markdown
- `bases.py:132` `_verify`, `integration.py:100` `_final_verification`: `verification_gate` with the caller-provided
  wording, then `run_suite` judged by `verification_passed_gate` → `VerifySuite` over `SuiteVerdictService.judge`.
```

- [ ] **Step 3: Run the map's meta-tests and the gates**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass. A failure names the map line and the reference that does not resolve, or the Findings entry whose last
sentence is not a closing; fix the map, never the meta-test.
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict` — expected: all green.

- [ ] **Step 4: Commit**

```bash
git add docs/project/engine-test-map/test_bases.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): am's test_bases.py, mapped to BasesService and VerifySuite"
```

---

## Self-review against the spec

- §1 / §1.1: no adapter, no `RecordStory`, no `git`-tier test (Global Constraints; Finding 1, 2 in Task 5).
- §2 steps 1-10: step 1 → row `no tips…`; 2 → `a relative repository…`; 3 → rows 5-7; 4 → `ensure(...)` in every
  journal and row `a failed ensure…`; 5.1 → `a resume without a resolver…`; 5.2 → rows `a resume parked…`,
  `a resume mid-merge…`, `a resume naming no tip…`, `a resumed tip that names no commit…`; 5.3-5.5 → same rows and
  `a stopped resumed resolver…`; 6 → rows 10-18 and `a conflict after a resume…`; 7 → `walk(...)` and
  `SUBTASK_RECORDED` before each walk; 8 → `MB::test_walk_failure`, rows 16, 17, 19; 9 → rows 20-22 and
  `MB::test_verdict_failure`; 10 → every success row. Propagation → rows 27-29 and `a refused verification…`.
- §3.1-3.4 → Tasks 1-3 with the exact fields, orders and fake journals. §3.5 → Task 4 (both builders updated).
- §4 D1-D4, §5 → Global Constraints and the service code (no `.exists()`, no `run_id`, synchronous).
- §6 → every listed test file; all 29 listed rows exist in `ROWS` (ids shortened, one per line), plus five Review
  Focus rows; `test_verify_suite` has one row per `VerifySuiteResult` variant and more.
- §7 → Task 5, Findings 1-6 each ending in a closing the meta-test accepts; README line added; counts table untouched.
- §9 → gates in the last step of every task; the `dead-code` rule handled by landing the new ports with `BasesService`.
<!-- task-pipeline: validated -->
