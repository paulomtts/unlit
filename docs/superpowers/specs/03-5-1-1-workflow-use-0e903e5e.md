# 03.5.1.1 workflow: use cases for git and merge that `runs` calls

Card `0e903e5e`, story S1 ("What `runs` stands on") of milestone 5. Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**).

## 1. Goal

`runs` will reach git, worktrees and merges only through `workflow`'s controller (M5 l. 68-70, the `WorkflowSteps`
port; M5 l. 210-211, Call 2: "`runs` has no git adapter of its own, so git still runs in one place"; P3 l. 146, "Git runs
only through one adapter"). This card adds to `workflow`'s `contract/` and `WorkflowController` the use cases that the
git calls of `am`'s `bases.py`, `integration.py`, `runs.py` and `orchestrate.py` need, and nothing more. No code in
`runs` changes.

## 2. The list (what the four `am` files call outside `workflow`)

Source: `/home/mtts/Code/agent-manager-pin/src/agent_manager/` at `74cc2a0`. This list goes verbatim (as a bullet
list) into the card's commit message and into `docs/project/engine-test-map/README.md` under a new section
`## Milestone 5: use cases added to workflow`, placed after `## Milestone 4: left for the composition root, milestone 5`
and before `## Not yet brought over`.

| # | `am` call site | What it runs | `unlit` use case |
|---|---|---|---|
| 1 | `runs.py:109` `_git_out` (callers `_branch_exists` l. 117, `_branch_candidates` l. 124, `resolve_base_branch` l. 129) | `git -C <root> rev-parse --verify --quiet refs/heads/<n>` and `refs/remotes/origin/<n>`; `for-each-ref --format=%(refname:short) refs/heads`; `symbolic-ref --quiet --short refs/remotes/origin/HEAD`; `symbolic-ref --quiet --short HEAD`. Stripped stdout, or `None` on any `GitError`. | `RunGit` (the caller strips and decides what a failure means) |
| 2 | `orchestrate.py:571` `refresh_git` | under the repository's git lock: `git -C <root> remote`; `fetch origin` only when `origin` is an exact entry; `worktree prune`. `GitError` and the lock timeout propagate. | `RefreshRepository` |
| 3 | `orchestrate.py:2884` `_local_branch_exists` | `rev-parse --verify --quiet refs/heads/<branch>`; exit 1 is `False`, any other `GitError` propagates; no lock. | `CheckRef` |
| 4 | `bases.py:105` `_missing_tips` → `steps/integrate.py:205` `_ref_exists` | `rev-parse --verify --quiet <tip>`; exit 1 is `False`, any other `GitError` propagates. | `CheckRef` |
| 5 | `bases.py:115` `_in_progress_tip` | `rev-parse --verify --quiet MERGE_HEAD` (its stdout, the sha; exit 1 is "no merge"); then per tip `rev-parse --verify <tip>^{commit}` compared to it. | `RunGit` (both commands; the exit code of a failure is in the result) |
| 6 | `bases.py:~325` `worktree.ensure(branch, base, worktree, repo_dir)` | the existing step, defaults (no fast-forward) | `EnsureWorktree` over `WorktreeService.ensure` |
| 7 | `bases.py:336`, `integration.py:224` `integrate.merge_tip(...)` | the existing step; the caller reads `conflict`, `files`, `already_merged`, and catches `MergeInProgressError` | `MergeTip` over `IntegrateService.merge_tip` |
| 8 | none of the four files; M5 l. 68 names it for `WorkflowSteps` (`am`'s resolver gate calls it inside `workflow`) | the existing step | `MeasureMerge` over `MergeGateService.measure_merge` |

Row 8 is kept because M5 l. 68 lists "measure a merge" among the `WorkflowSteps` operations and the card names it; it is
a thin exposure of a service that already exists. The README section says so in one line.

Not on the list, and not added: the card-status write and roll-up (M5 l. 69, a later card of S1/S6 adds it when it needs
it), and `walk_subtask` (already there).

## 3. Observable behavior

All new commands are frozen dataclasses in `unlit/modules/workflow/contract/commands.py`; all new results are frozen
dataclasses in `unlit/modules/workflow/contract/results.py`, each union named `<UseCase>Result`; every new name is
re-exported from `unlit/modules/workflow/contract/__init__.py` and listed in its `__all__`. The controller turns every
failure listed below into a result variant (the shape `walk_subtask` already uses); it never raises one of them.

### 3.1 Shared failure variants

| Variant | Fields | When |
|---|---|---|
| `StepRefused` | `message: str` | an input guard raised `ValueError` before git ran; `message` is `str(error)` |
| `GitFailed` | `message: str`, `exit_code: int \| None` | a `GitError` propagated out of the service; `message` is `str(error)` (it carries the message, the argv and the exit code, the text `am` showed when it propagated), `exit_code` is `error.exit_code` (`None` when git could not start) |
| `RepositoryBusy` | `repo: str`, `message: str` | a `RepositoryLockTimeoutError`; `repo` is `error.repo`, `message` is `str(error)` |
| `MergeInProgress` | `worktree: str`, `message: str` | a `MergeInProgressError`; `worktree` is `error.worktree`, `message` is `str(error)` (the text that already tells a human to finish the merge and relaunch) |

An `OSError` (only `MeasureMerge` reads files) and any exception not listed here propagate unchanged, as for
`walk_subtask`.

### 3.2 `run_git(cmd: RunGit) -> RunGitResult`

`RunGit(repo: Path, argv: tuple[str, ...])`. Runs `git -C <repo> <argv...>` through the one `GitPort`, each element one
argument, no shell, no lock.

- `GitRan(stdout: str)`: git exited 0; `stdout` is git's whole stdout, untouched (trailing newline kept; the caller
  strips, as `am`'s `_git_out` did).
- `GitFailed`: git exited non-zero or could not start. The caller tells "absent" (exit 1 of a `--quiet` probe) from a
  broken repository (exit 128) by `exit_code`; this use case swallows nothing.
- `StepRefused`: `repo` is not an absolute path (text stripped empty or relative), or `argv` is empty. Message:
  `run_git needs an absolute path for repo, got <repo!r>` or `run_git needs at least one git argument, got ()`. Git does
  not run.

`RunGitResult = GitRan | GitFailed | StepRefused`.

### 3.3 `check_ref(cmd: CheckRef) -> CheckRefResult`

`CheckRef(repo: Path, ref: str)`. Runs exactly `git -C <repo> rev-parse --verify --quiet <ref>`, no lock.

- `RefChecked(exists=True)`: exit 0.
- `RefChecked(exists=False)`: exit 1 (the ref does not resolve).
- `GitFailed`: any other `GitError` (exit 128 "not a git repository", git not startable). Never turned into `False`.
- `StepRefused`: `repo` not absolute (`check_ref needs an absolute path for repo, got <repo!r>`) or `ref` blank
  (`check_ref needs a non-empty ref, got <ref!r>`). Git does not run.

`CheckRefResult = RefChecked | GitFailed | StepRefused`.

Note for the `runs` card that ports `resolve_base_branch`: `am`'s `_branch_exists` treats every `GitError` as "absent".
Whether `runs` keeps that (by reading `GitFailed` as absent) or reports it is that card's decision and that card's
deviation entry; this card records no deviation, because `CheckRef` carries `am`'s `_ref_exists` and
`_local_branch_exists` semantics exactly.

### 3.4 `refresh_repository(cmd: RefreshRepository) -> RefreshRepositoryResult`

`RefreshRepository(repo: Path)`. Inside one hold of `RepositoryLock.held(<repo>)`, in this order:
`git -C <repo> remote`; when `origin` is one of its whitespace-separated entries exactly (`upstream`, `origin-mirror`
are not), `git -C <repo> fetch origin`; then `git -C <repo> worktree prune`.

- `RepositoryRefreshed(fetched: bool)`: all ran; `fetched` says whether the fetch ran.
- `RepositoryBusy`: the lock wait ran out; no git command ran.
- `GitFailed`: a command failed; no later command ran; the lock was released.
- `StepRefused`: `repo` not absolute (`refresh_repository needs an absolute path for repo, got <repo!r>`); no lock
  taken, no git run.

`RefreshRepositoryResult = RepositoryRefreshed | GitFailed | RepositoryBusy | StepRefused`.

### 3.5 `ensure_worktree(cmd: EnsureWorktree) -> EnsureWorktreeResult`

`EnsureWorktree(branch: str, base: str, worktree: Path, repo_dir: Path, fast_forward: bool = False)`. Calls
`WorktreeService.ensure(branch, base, worktree, repo_dir, fast_forward)` and reports its dict as
`WorktreeEnsured(branch: str, worktree: str, branch_existed: bool, worktree_existed: bool, created: bool,
commit_count: int, base_fast_forwarded: bool)`; `base_fast_forwarded` is `False` when the dict has no such key. The
service's existing contract is unchanged (its docstring governs every git command and lock).

Failures: `StepRefused` (blank `branch`/`base`, non-absolute `worktree`/`repo_dir`, the service's own message),
`GitFailed`, `RepositoryBusy`.

`EnsureWorktreeResult = WorktreeEnsured | StepRefused | GitFailed | RepositoryBusy`.

### 3.6 `merge_tip(cmd: MergeTip) -> MergeTipResult`

`MergeTip(repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str)`. Calls
`IntegrateService.merge_tip` and reports its dict as `TipMerged(created: bool, conflict: bool, files: tuple[str, ...],
merged: str | None, already_merged: bool, detail: str)`, values as the service returned them (`files` as a tuple, in
git's order). A conflict is a `TipMerged` with `conflict=True`, not a failure: the merge is left in progress for a
resolver, exactly as the service does.

Failures: `MergeInProgress`, `StepRefused`, `GitFailed`, `RepositoryBusy` (from the `ensure` inside).

`MergeTipResult = TipMerged | MergeInProgress | StepRefused | GitFailed | RepositoryBusy`.

### 3.7 `measure_merge(cmd: MeasureMerge) -> MeasureMergeResult`

`MeasureMerge(worktree: Path)`. Calls `MergeGateService.measure_merge(worktree)` and reports
`MergeMeasured(merge_in_progress: bool, status: str, marked_files: tuple[str, ...])`. Changes nothing.

Failures: `GitFailed`. An `OSError` reading a touched file propagates (§3.1).

`MeasureMergeResult = MergeMeasured | GitFailed`.

### 3.8 The controller's constructor

`WorkflowController(walk: WalkService, *, worktree: WorktreeService, integrate: IntegrateService,
merge_gate: MergeGateService, repository: RepositoryGitService)`. The two test-side constructions
(`tests/modules/workflow/walk_rig.py:477`, `tests/modules/workflow/application/helpers.py:148`) are updated to pass the
four services built over the fakes they already hold. `unlit/bootstrap/` is not touched (M5 l. 195-197: S8 is the first
card that touches it).

## 4. Where the code goes

Run `uv run xarch where <path>` before creating each file (CLAUDE.md, card rules). Already confirmed:

- `unlit/modules/workflow/application/services/repository_git_service.py` (new): `RepositoryGitService(git: GitPort,
  lock: RepositoryLock)` with `run(repo, argv) -> str`, `ref_exists(repo, ref) -> bool`, `refresh(repo) -> bool`. It holds
  the three sequences of §3.2-3.4; its input guards raise `ValueError` with the messages above. The guards (the
  messages of §3.2-3.4: `required_absolute` and `required_name` in `logic/worktree.py` hard-code `worktree.ensure` in
  their text, so they cannot be reused) and "is `origin` an exact entry of `git remote`'s output" are pure rules: they go
  in `application/logic/repository_git.py` (confirm with `xarch where`), not in the service, and are tested in the unit
  tier.
- `unlit/modules/workflow/contract/commands.py`, `contract/results.py`, `contract/__init__.py`: the new dataclasses and
  unions.
- `unlit/modules/workflow/application/controller.py`: six new methods, each a `try` over one service call mapping the
  exceptions of §3.1 to their variants.

No new port, no new adapter, no new fake. In particular no `WorkflowSteps` Protocol in `runs` (the dead-code guard
refuses an unused port; the card that first calls these from `runs` adds it, M5 l. 79-80). `GitPort` and
`RepositoryLock` are the existing ports; `RepositoryLock` still has no adapter (README, "Milestone 4: left for the
composition root", 4th entry, closed by S8).

## 5. Tests

All tests named here use `FakeGitPort`, `FakeRepositoryLock` (pass `FakeGitPort.calls` as its journal to see lock and
git interleaved) and `FakeFiles` from `tests/fakes/`; none is new. No `#` comments; test names state behavior;
parametrized tables where cases share a shape (`docs/project/testing.md` §5.2).

| File | Tier (from `xarch where`) | Why this tier | What it proves |
|---|---|---|---|
| `tests/modules/workflow/application/services/test_repository_git_service.py` | integration | `xarch where` names it as the service's test; the tier drives the real controller over fakes and asserts the `Result` | `run_git`: `GitRan` with stdout untouched (trailing newline kept) and the argv sent is `-C <repo> + argv`; `GitFailed` with `exit_code` 1, 128 and `None`, `message == str(error)`; `StepRefused` for a relative repo, a blank repo and an empty argv, with no git call. `check_ref`: `RefChecked(True)` on exit 0, `RefChecked(False)` on exit 1, `GitFailed` on exit 128 and on `None`, the exact argv; `StepRefused` for a blank ref and a relative repo. `refresh_repository`: with `origin` → `RepositoryRefreshed(True)` and the journal `lock, remote, fetch origin, worktree prune, unlock`; with `upstream\norigin-mirror` and with no remote → `RepositoryRefreshed(False)` and no fetch; a busy lock → `RepositoryBusy(repo, message)` and no git call; `fetch` failing → `GitFailed`, no prune, journal ends `unlock`; `remote` failing → `GitFailed`, nothing after; relative repo → `StepRefused`, journal empty |
| `tests/modules/workflow/application/test_step_use_cases.py` | integration | mirrors `application/controller.py`; asserts the `Result` of each step use case | `ensure_worktree`: a new worktree → `WorktreeEnsured(... created=True, base_fast_forwarded=False)` (reuse `worktree_answers.py`); an existing one → `created=False, worktree_existed=True`; `fast_forward=True` that fast-forwards → `base_fast_forwarded=True`; blank branch → `StepRefused` with the service's message; busy lock → `RepositoryBusy`; a failing `worktree add` → `GitFailed`. `merge_tip`: clean merge → `TipMerged(conflict=False, merged=<tip>)`; already merged → `already_merged=True`; conflict → `TipMerged(conflict=True, files=(...), merged=None, detail=<first line>)` (reuse `integrate_answers.py`); a merge in progress → `MergeInProgress(worktree, str(error))`; blank tip → `StepRefused`; a non-conflict git failure → `GitFailed`. `measure_merge`: in progress → `MergeMeasured(True, status, ("a.js",))`; finished → `MergeMeasured(False, "", ())`; a `status` failure → `GitFailed` |
| `tests/modules/workflow/contract/test_commands.py` (extend) | integration (contract) | where the existing contract tests live | each new command is frozen and compares by value; `EnsureWorktree.fast_forward` defaults to `False` |
| `tests/modules/workflow/contract/test_results.py` (extend) | integration (contract) | as above | each new result variant constructs, compares equal by value and differs by any field |
| `tests/modules/workflow/application/logic/test_repository_git.py` | unit | pure rule, no I/O | the guard messages; `origin` exact-entry match (`origin` yes; `upstream`, `origin-mirror`, empty no) |

The existing tests of `WorktreeService`, `IntegrateService`, `MergeGateService` and the walk stay as they are and green
(the constructor change in the two helpers is the only test-side edit outside the new and extended files).

No test-map file (the card says so): the `am` behaviors these use cases carry are already mapped by milestone 4's
`worktree`, `integrate` and merge-gate rows. The three meta-tests stay green: the README section names no test in a
verdict column, and no test waits on the wall clock.

## 6. Docs

- `docs/project/engine-test-map/README.md`: new section `## Milestone 5: use cases added to workflow` (position in §2),
  holding the §2 list as bullets: `am` call site → `unlit` use case, and the one line on row 8.
- The commit message carries the same list.
- `docs/project/engine-deviations.md`: no entry. The new failure-as-result shapes change no behavior a caller of `am`
  saw; the guard messages for `run_git`, `check_ref` and `refresh_repository` are new inputs `am` never validated (its
  callers always passed a resolved root), so there is nothing for the replay to expect differently.

## 7. Out of scope

- Any file under `unlit/modules/runs/`, including a `WorkflowSteps` port or its adapter (the first `runs` card that calls
  these: S1's `runs.py` card, S3's bases and integration cards, S6's run cards).
- The card-status write and roll-up use case (M5 l. 69; a later card).
- A `RepositoryLock` adapter and anything in `unlit/bootstrap/` (S8, M5 l. 191, l. 118-119).
- Porting `resolve_base_branch`, `_in_progress_tip`, `_missing_tips`, `refresh_git`'s caller (their own cards); deciding
  how `runs` reads `GitFailed` in `_branch_exists`.
- Anything under `tests/scenario/`; the pinned `am` checkout (read only).

## 8. Inherited constraints (with source)

- Other modules are reached only through their `contract/` and controller (card rules; P3 l. 135-136).
- A port lands only with its first user (M5 l. 79-80).
- `runs` has no git adapter; git runs through `workflow`'s `GitPort` (M5 l. 210-211; P3 l. 146).
- Controller turns failures into results (P3 l. 139-140).
- No `#` comments; contract-only docstrings, never naming `am` (CLAUDE.md, "Rules for every card").
- Tests in the tier their folder gives them; no private names; nothing skipped (M5 §6 l. 124-137; card rules).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
