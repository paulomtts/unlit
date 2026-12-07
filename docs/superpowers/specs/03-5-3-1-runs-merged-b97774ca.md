# 03.5.3.1 runs: merged bases — design spec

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

## 1. What this card delivers

A sequence, `BasesService.build`, that builds a multi-blocker story's merged base branch, exactly as `am`'s
`bases.build` does: cut the base from the first blocker tip, merge every other tip into it, hand a conflicting tip to the
`integrate` workflow, verify the result once, and report what it merged. It is reached through three ports of `runs`
(`WorkflowSteps`, extended; `SubtaskWalker` and `RunRecords`, new) and proved with fakes of them. `workflow` gains one
use case, `verify_suite`, that the later adapter of `WorkflowSteps` will call (M5 §3 l. 68-70).

### 1.1 What this card cannot deliver, and why (read before planning)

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

## 2. Behaviour of `BasesService.build`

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

## 3. Parts and their contracts

Placement was checked with `uv run xarch where`; the planner re-runs it for every file before creating it.

### 3.1 `runs` domain (unit tier)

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

### 3.2 `runs` pure rules (unit tier)

`unlit/modules/runs/application/logic/merged_base.py` (test `tests/modules/runs/application/logic/test_merged_base.py`):
`resolver_card_id(story_id) -> "base-<story_id>"`; `bases_story() -> StoryRun(card_id="bases", title="Merged bases",
level=0, status="started")`; `resolver_context(tip, files, commands, allow_no_verification)`; the texts of section 2
(`missing_tips_detail`, `no_resolver_detail`, `no_resume_resolver_detail`, `unfinished_merge_detail`); `walk_failure(tip,
branch, worktree, end: WalkEnd) -> BaseFailed | None`; `verdict_failure(branch, worktree, verdict: SuiteVerdict) ->
BaseFailed | None`; `is_already_merged(merge: TipMerge, tip, resolved) -> bool`. Every text is pinned whole in a table
row.

### 3.3 `runs` ports (integration tier, each proved against its fake)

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

### 3.4 Fakes (`tests/fakes/`)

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

### 3.5 `workflow`: the `verify_suite` use case (integration tier)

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

## 4. Decisions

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

## 5. Identity wording

None of `bases.py`'s texts names `am`, `brd` or `AM_`; they are carried verbatim. Docstrings state contracts only; the
two `#` comments of `am` (l. 339-340, 374-375) become docstring sentences or are dropped (`no-comments` guard).

## 6. Tests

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

## 7. The test map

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

## 8. Out of scope

- Every adapter over another module's controller, and `RecordStory` in `runstore` (1.1, Finding 1).
- The merged-base lane and the base-only lane, running `build` off the loop, `BaseFailed` → stop and record (card
  03.5.5.2, `06229e10`); `orchestrate.py`'s plan of resolver cards (S4/S5).
- The milestone's integration (`integration.py`, card 03.5.3.2, `da5cbc72`), which reuses `VerifySuite`,
  `SubtaskWalker` and `RunRecords` and adds its own texts.
- Reading the resolver's checkpoint for a resume (card 03.5.4.2, `8742a042`).
- `runs`' controller use cases and the composition root (S8); the README's milestone-5 counts (S10).
- `tests/scenario/` is not touched.

## 9. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at every commit. If `xarch` refuses a
port or a domain value as unused, it is named by `BasesService` or its fake test; if it still refuses, stop and say so.
