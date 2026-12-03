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

---

# 03.5.1.1 workflow: use cases for git and merge that `runs` calls — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add to `workflow`'s `contract/` and `WorkflowController` six use cases (`run_git`, `check_ref`,
`refresh_repository`, `ensure_worktree`, `merge_tip`, `measure_merge`) that return results instead of raising, so the
later `runs` cards reach git only through `workflow`.

**Architecture:** One new service, `RepositoryGitService` (over the existing `GitPort` and `RepositoryLock`), holds the
three new git sequences; its input guards and the "`origin` is listed" rule are pure functions in
`application/logic/repository_git.py`. The other three use cases wrap the existing `WorktreeService.ensure`,
`IntegrateService.merge_tip` and `MergeGateService.measure_merge`. The controller gets the four services as keyword
arguments and maps `ValueError`, `GitError`, `RepositoryLockTimeoutError` and `MergeInProgressError` to result variants.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-5-1-1-workflow-use-0e903e5e.md` (prepended above, verbatim).

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only: never history, implementation, or a comparison with `am`; never name `am`.
- No file under `unlit/modules/runs/`, `unlit/bootstrap/` or `tests/scenario/` changes. The pinned `am` checkout is read only.
- No new port, no new adapter, no new fake. No `WorkflowSteps` Protocol.
- Never loosen the profile, a guard, a gate or an existing test; never skip a test.
- Line length 140 (`ruff.toml`). Import order is `ruff`'s (rule `I`): after adding imports, run `uv run ruff check --fix` and keep
  its order. `pytest.mark.parametrize` names are one comma-separated string; rows are a list of
  `pytest.param(...)`, each with an `id`. `pytest.raises(ValueError)` needs `match=` (ruff `PT011`).
- Test names state behavior. Tests use `FakeGitPort`, `FakeRepositoryLock`, `FakeFiles` from `tests/fakes/`.
- `docs/project/engine-deviations.md`: no entry.
- Run `uv run xarch where <path>` before creating a file (already confirmed for every file this plan creates; the
  results are quoted in "Corrections to the spec" below).

## Corrections to the spec found while planning

1. **Test files: one per use case, in `tests/modules/workflow/application/`.** The `scenario-coverage` guard
   (`architecture/unlit/unlit.yaml`, `guards.scenario-coverage`; it runs under `xarch check --strict` and under
   `tests/architecture/test_rules.py`, i.e. under `uv run pytest -q`) requires, for every `contract` union named
   `*Result`, an integration-tier file `test_<use_case snake>.py` holding a table test whose parameters include
   `given, when, then`, with one row per variant of the union, and the `then` cell of each row a literal constructor of that
   variant (a helper call such as `ensured(...)` is refused: `has ensured in its then column, which is not a variant`).
   Spec §5 names two files (`services/test_repository_git_service.py`, `test_step_use_cases.py`); with those names the
   guard reports six violations (`RunGitResult has no test file test_run_git.py` ...). So the six use cases get six files,
   `test_run_git.py`, `test_check_ref.py`, `test_refresh_repository.py`, `test_ensure_worktree.py`, `test_merge_tip.py`,
   `test_measure_merge.py`, in `tests/modules/workflow/application/` (`xarch where` there: integration tier, mirrors
   `application/controller.py`, may import it and `application/services/`). The tables carry the rows of spec §5 unchanged;
   only their grouping into files moved. Extra parameters beside `given, when, then` (`calls`, `busy`, `folders`) are
   accepted by the guard; `test_measure_merge.py` folds the touched files into `given` because it has no such extra column.
   They still reach the controller through `helpers.py`'s `step_parts`, as `test_walk_subtask.py` reaches it through
   `walk_parts`.
2. **Where the dicts become results.** `logic/` may not import `contract/`, and the three existing services keep their
   dict contracts (spec §3.5-3.7). The controller therefore builds `WorktreeEnsured`, `TipMerged` and `MergeMeasured`
   from the dict the service returned (the controller's litmus: "return what the service assembled on success"), with
   no rule of its own: the only read beyond a plain key is `report.get("base_fast_forwarded", False)`, which is the
   service's documented contract (the key is present only when it is `True`).
3. **`walk_parts` gets a `lock` parameter** so `step_parts` can pass a `FakeRepositoryLock` that journals into
   `git.calls` and holds `busy` repositories. Its default stays `FakeRepositoryLock()`, so no existing walk test sees
   lock events it did not see before.

## Review Focus

1. `refresh_repository` when `fetch` succeeds and `worktree prune` fails: expect `GitFailed` with prune's exit code, and
   the lock released (journal ends `unlock`). Pinned in Task 3 (`id="a failing prune is reported and the lock released"`).
2. `refresh_repository` when `git remote` lists `origin` among other remotes (`origin\nupstream\n`): expect the fetch to
   run (`fetched=True`). Pinned in Task 3 (`id="origin among other remotes is fetched"`).
3. `run_git` with an argument holding a space (`--format=%H %s`): expect it to reach git as one argument. Pinned in
   Task 3 (`id="an argument holding a space reaches git as one argument"`).
4. `merge_tip` when the repository's lock is busy while the integration worktree is being made: expect
   `RepositoryBusy(repo, message)`, not an exception. Pinned in Task 4 (`id="a busy lock while making the worktree is reported"`).
5. `measure_merge` when a touched file cannot be read: expect the `OSError` to propagate, never to be read as
   `GitFailed` or as "no markers". Pinned in Task 4 (`test_measure_merge_lets_an_unreadable_touched_file_propagate`).

## File map

| File | Status | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/repository_git.py` | create | `required_repo`, `required_argv`, `required_ref`, `has_origin` |
| `tests/modules/workflow/application/logic/test_repository_git.py` | create | unit tests of those four rules |
| `unlit/modules/workflow/contract/commands.py` | modify | six new commands |
| `unlit/modules/workflow/contract/results.py` | modify | four shared failure variants, six success variants, six unions |
| `unlit/modules/workflow/contract/__init__.py` | modify | re-export every new name, listed in `__all__` |
| `tests/modules/workflow/contract/test_commands.py` | modify | new commands frozen, by value, `fast_forward` default |
| `tests/modules/workflow/contract/test_results.py` | modify | new variants construct, equal by value, differ by any field |
| `unlit/modules/workflow/application/services/repository_git_service.py` | create | `RepositoryGitService.run/ref_exists/refresh` |
| `unlit/modules/workflow/application/controller.py` | modify | new constructor; six new methods |
| `tests/modules/workflow/application/helpers.py` | modify | `walk_parts(lock=...)`, the four services, `step_parts` |
| `tests/modules/workflow/walk_rig.py` | modify | `WorkflowController(...)` with the four services |
| `tests/modules/workflow/application/test_run_git.py` | create | `run_git` table |
| `tests/modules/workflow/application/test_check_ref.py` | create | `check_ref` table |
| `tests/modules/workflow/application/test_refresh_repository.py` | create | `refresh_repository` table |
| `tests/modules/workflow/application/test_ensure_worktree.py` | create | `ensure_worktree` table |
| `tests/modules/workflow/application/test_merge_tip.py` | create | `merge_tip` table |
| `tests/modules/workflow/application/test_measure_merge.py` | create | `measure_merge` table and the unreadable-file test |
| `docs/project/engine-test-map/README.md` | modify | section `## Milestone 5: use cases added to workflow` |

---

### Task 1: The pure rules of the repository's git use cases

**Files:**
- Create: `unlit/modules/workflow/application/logic/repository_git.py`
- Test: `tests/modules/workflow/application/logic/test_repository_git.py`

**Interfaces:**
- Consumes: nothing.
- Produces (Task 3 relies on these exact names):
  - `required_repo(value: object, use_case: str) -> str`
  - `required_argv(argv: Sequence[str]) -> list[str]`
  - `required_ref(value: object) -> str`
  - `has_origin(remotes: str) -> bool`

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/logic/test_repository_git.py`:

```python
"""Unit: the input guards of the repository's git use cases, and whether a remote listing holds `origin`."""

from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.repository_git import has_origin, required_argv, required_ref, required_repo


@pytest.mark.parametrize("value, use_case, kept", [
    pytest.param("/abs/repo", "run_git", "/abs/repo", id="an absolute text path is kept"),
    pytest.param(Path("/abs/repo"), "check_ref", "/abs/repo", id="an absolute path object is kept as text"),
    pytest.param("  /abs/repo ", "refresh_repository", "/abs/repo", id="a padded absolute path is stripped"),
])
def test_an_absolute_repo_is_kept_as_stripped_text(value, use_case, kept):
    assert required_repo(value, use_case) == kept


@pytest.mark.parametrize("value, use_case, message", [
    pytest.param(Path("repo"), "run_git", "run_git needs an absolute path for repo, got PosixPath('repo')",
                 id="a relative path is refused"),
    pytest.param("   ", "check_ref", "check_ref needs an absolute path for repo, got '   '", id="a blank text is refused"),
    pytest.param("", "refresh_repository", "refresh_repository needs an absolute path for repo, got ''",
                 id="an empty text is refused"),
    pytest.param(None, "run_git", "run_git needs an absolute path for repo, got None", id="a value that is not a path is refused"),
])
def test_a_repo_that_is_not_absolute_is_refused_naming_the_use_case(value, use_case, message):
    with pytest.raises(ValueError, match="needs an absolute path for repo") as raised:
        required_repo(value, use_case)

    assert str(raised.value) == message


@pytest.mark.parametrize("argv, kept", [
    pytest.param(("remote",), ["remote"], id="one argument is kept"),
    pytest.param(["log", "--format=%H %s"], ["log", "--format=%H %s"], id="an argument holding a space stays one argument"),
])
def test_git_arguments_are_kept_in_order_as_a_new_list(argv, kept):
    assert required_argv(argv) == kept


@pytest.mark.parametrize("argv", [
    pytest.param((), id="an empty tuple is refused"),
    pytest.param([], id="an empty list is refused"),
])
def test_no_git_arguments_are_refused(argv):
    with pytest.raises(ValueError, match="at least one git argument") as raised:
        required_argv(argv)

    assert str(raised.value) == "run_git needs at least one git argument, got ()"


def test_a_named_ref_is_kept_as_given():
    assert required_ref("refs/heads/main") == "refs/heads/main"


@pytest.mark.parametrize("value, message", [
    pytest.param("", "check_ref needs a non-empty ref, got ''", id="an empty ref is refused"),
    pytest.param("   ", "check_ref needs a non-empty ref, got '   '", id="a blank ref is refused"),
    pytest.param(None, "check_ref needs a non-empty ref, got None", id="a ref that is not text is refused"),
])
def test_a_blank_ref_is_refused(value, message):
    with pytest.raises(ValueError, match="needs a non-empty ref") as raised:
        required_ref(value)

    assert str(raised.value) == message


@pytest.mark.parametrize("remotes, listed", [
    pytest.param("origin\n", True, id="origin alone is listed"),
    pytest.param("upstream\norigin\n", True, id="origin among other remotes is listed"),
    pytest.param("upstream\norigin-mirror\n", False, id="a remote whose name only starts with origin is not origin"),
    pytest.param("upstream\n", False, id="another remote is not origin"),
    pytest.param("", False, id="no remote at all is not origin"),
])
def test_has_origin_matches_only_an_exact_entry(remotes, listed):
    assert has_origin(remotes) is listed
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/modules/workflow/application/logic/test_repository_git.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.repository_git'`.

- [ ] **Step 3: Write minimal implementation**

Create `unlit/modules/workflow/application/logic/repository_git.py`:

```python
from collections.abc import Sequence
from pathlib import Path


def required_repo(value: object, use_case: str) -> str:
    """`value`'s text, stripped, when `value` is a string or a `Path` whose stripped text is a non-empty absolute path;
    otherwise `ValueError("<use_case> needs an absolute path for repo, got <value!r>")`, the repr of the value as given."""
    if isinstance(value, (str, Path)):
        text = str(value).strip()
        if text != "" and Path(text).is_absolute():
            return text
    raise ValueError(f"{use_case} needs an absolute path for repo, got {value!r}")


def required_argv(argv: Sequence[str]) -> list[str]:
    """`argv` as a new list, in order, when it holds at least one argument; otherwise
    `ValueError("run_git needs at least one git argument, got ()")`."""
    if len(argv) == 0:
        raise ValueError(f"run_git needs at least one git argument, got {tuple(argv)!r}")
    return list(argv)


def required_ref(value: object) -> str:
    """`value` as given, when it is a string that is not blank; otherwise
    `ValueError("check_ref needs a non-empty ref, got <value!r>")`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"check_ref needs a non-empty ref, got {value!r}")
    return value


def has_origin(remotes: str) -> bool:
    """Whether `origin` is exactly one of the whitespace-separated entries of a `git remote` listing; a name that only
    starts or ends with `origin` is not, and an empty listing holds none."""
    return "origin" in remotes.split()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/modules/workflow/application/logic/test_repository_git.py -q`
Expected: PASS (all rows).

Then: `uv run ruff check && uv run xarch check --strict`. Expected: clean. If `xarch` reports the four functions as
having no caller in `unlit/`, that finding closes in Task 3, which calls them; any other finding is fixed now.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/repository_git.py tests/modules/workflow/application/logic/test_repository_git.py
git commit -m "feat(workflow): pure rules of the repository git use cases"
```

---

### Task 2: The contract: six commands, their results and unions

**Files:**
- Modify: `unlit/modules/workflow/contract/commands.py` (append after `WalkSubtask`, end of file)
- Modify: `unlit/modules/workflow/contract/results.py` (append after `WalkSubtaskResult`, end of file)
- Modify: `unlit/modules/workflow/contract/__init__.py` (whole file)
- Test: `tests/modules/workflow/contract/test_commands.py`, `tests/modules/workflow/contract/test_results.py` (append)

**Interfaces:**
- Consumes: nothing.
- Produces (Tasks 3 and 4 import all of these from `unlit.modules.workflow.contract`):
  - Commands: `RunGit(repo: Path, argv: tuple[str, ...])`, `CheckRef(repo: Path, ref: str)`,
    `RefreshRepository(repo: Path)`, `EnsureWorktree(branch: str, base: str, worktree: Path, repo_dir: Path,
    fast_forward: bool = False)`, `MergeTip(repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str,
    tip: str)`, `MeasureMerge(worktree: Path)`.
  - Shared failures: `StepRefused(message: str)`, `GitFailed(message: str, exit_code: int | None)`,
    `RepositoryBusy(repo: str, message: str)`, `MergeInProgress(worktree: str, message: str)`.
  - Successes: `GitRan(stdout: str)`, `RefChecked(exists: bool)`, `RepositoryRefreshed(fetched: bool)`,
    `WorktreeEnsured(branch: str, worktree: str, branch_existed: bool, worktree_existed: bool, created: bool,
    commit_count: int, base_fast_forwarded: bool)`, `TipMerged(created: bool, conflict: bool, files: tuple[str, ...],
    merged: str | None, already_merged: bool, detail: str)`, `MergeMeasured(merge_in_progress: bool, status: str,
    marked_files: tuple[str, ...])`.
  - Unions: `RunGitResult`, `CheckRefResult`, `RefreshRepositoryResult`, `EnsureWorktreeResult`, `MergeTipResult`,
    `MeasureMergeResult`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/contract/test_commands.py` (and add the new names to its contract import, which
becomes the import below; also add `import pytest` to the imports at the top of the file):

```python
from unlit.modules.workflow.contract import (
    AgentSettings,
    CheckRef,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    RunPlace,
    WalkSubtask,
)
```

```python
STEP_COMMANDS = [
    pytest.param(lambda: RunGit(Path("/abs/repo"), ("remote",)), id="run git"),
    pytest.param(lambda: CheckRef(Path("/abs/repo"), "refs/heads/main"), id="check a ref"),
    pytest.param(lambda: RefreshRepository(Path("/abs/repo")), id="refresh a repository"),
    pytest.param(lambda: EnsureWorktree("m1/task-9", "main", Path("/abs/wt"), Path("/abs/repo")), id="ensure a worktree"),
    pytest.param(lambda: MergeTip(Path("/abs/repo"), Path("/abs/wt"), "m5-integrate", "main", "m5/story-a"), id="merge a tip"),
    pytest.param(lambda: MeasureMerge(Path("/abs/wt")), id="measure a merge"),
]


@pytest.mark.parametrize("make", STEP_COMMANDS)
def test_a_step_command_compares_by_value(make):
    assert make() == make()


@pytest.mark.parametrize("make", STEP_COMMANDS)
def test_a_step_command_is_frozen(make):
    command = make()
    first = dataclasses.fields(command)[0].name

    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(command, first, None)


def test_ensure_worktree_does_not_fast_forward_unless_asked():
    assert EnsureWorktree("m1/task-9", "main", Path("/abs/wt"), Path("/abs/repo")).fast_forward is False


def test_step_commands_differ_by_any_field():
    assert (RunGit(Path("/abs/repo"), ("remote",)) != RunGit(Path("/abs/repo"), ("worktree", "prune")),
            CheckRef(Path("/abs/repo"), "a") != CheckRef(Path("/abs/other"), "a"),
            EnsureWorktree("b", "main", Path("/w"), Path("/r")) != EnsureWorktree("b", "main", Path("/w"), Path("/r"), True),
            MergeTip(Path("/r"), Path("/w"), "i", "main", "t") != MergeTip(Path("/r"), Path("/w"), "i", "main", "u"),
            MeasureMerge(Path("/w")) != MeasureMerge(Path("/v"))) == (True, True, True, True, True)
```

Append to `tests/modules/workflow/contract/test_results.py`, replacing its contract import with:

```python
from unlit.modules.workflow.contract import (
    CheckpointMismatched,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeMeasured,
    RefChecked,
    RepositoryBusy,
    RepositoryRefreshed,
    StepRefused,
    SubtaskSummary,
    SubtaskWalked,
    TipMerged,
    WalkBusy,
    WalkRefused,
    WorktreeEnsured,
)
```

```python
@pytest.mark.parametrize("make", [
    pytest.param(lambda: StepRefused("check_ref needs a non-empty ref, got ''"), id="a refused step"),
    pytest.param(lambda: GitFailed("no output (argv=['remote'], exit_code=1)", 1), id="a git failure with an exit code"),
    pytest.param(lambda: GitFailed("could not run git: gone (argv=['remote'], exit_code=None)", None),
                 id="a git failure where git could not start"),
    pytest.param(lambda: RepositoryBusy("/abs/repo", "held"), id="a busy repository"),
    pytest.param(lambda: MergeInProgress("/abs/wt", "finish it"), id="a merge in progress"),
    pytest.param(lambda: GitRan("main\n"), id="git ran"),
    pytest.param(lambda: RefChecked(True), id="a ref checked"),
    pytest.param(lambda: RepositoryRefreshed(False), id="a repository refreshed"),
    pytest.param(lambda: WorktreeEnsured("b", "/abs/wt", False, False, True, 0, False), id="a worktree ensured"),
    pytest.param(lambda: TipMerged(True, False, (), "m5/story-a", False, ""), id="a tip merged"),
    pytest.param(lambda: MergeMeasured(True, "UU a.js\n", ("a.js",)), id="a merge measured"),
])
def test_step_result_variants(make):
    assert make() == make()


def test_step_results_differ_by_any_field():
    ensured = WorktreeEnsured("b", "/abs/wt", False, False, True, 0, False)
    merged = TipMerged(True, False, (), "t", False, "")
    measured = MergeMeasured(True, "UU a.js\n", ("a.js",))

    assert [
        StepRefused("a") != StepRefused("b"),
        GitFailed("m", 1) != GitFailed("m", 128),
        GitFailed("m", None) != GitFailed("n", None),
        RepositoryBusy("/a", "m") != RepositoryBusy("/b", "m"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/a", "n"),
        MergeInProgress("/w", "m") != MergeInProgress("/v", "m"),
        MergeInProgress("/w", "m") != MergeInProgress("/w", "n"),
        GitRan("a\n") != GitRan("a"),
        RefChecked(True) != RefChecked(False),
        RepositoryRefreshed(True) != RepositoryRefreshed(False),
        ensured != WorktreeEnsured("c", "/abs/wt", False, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/vt", False, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", True, False, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, True, True, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, False, 0, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, True, 1, False),
        ensured != WorktreeEnsured("b", "/abs/wt", False, False, True, 0, True),
        merged != TipMerged(False, False, (), "t", False, ""),
        merged != TipMerged(True, True, (), "t", False, ""),
        merged != TipMerged(True, False, ("a.js",), "t", False, ""),
        merged != TipMerged(True, False, (), None, False, ""),
        merged != TipMerged(True, False, (), "t", True, ""),
        merged != TipMerged(True, False, (), "t", False, "d"),
        measured != MergeMeasured(False, "UU a.js\n", ("a.js",)),
        measured != MergeMeasured(True, "", ("a.js",)),
        measured != MergeMeasured(True, "UU a.js\n", ()),
    ] == [True] * 26
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/contract -q`
Expected: FAIL at collection with `ImportError: cannot import name 'CheckRef' from 'unlit.modules.workflow.contract'`
(and `'GitFailed'` for the results file).

- [ ] **Step 3: Write minimal implementation**

Append to `unlit/modules/workflow/contract/commands.py` (its imports already hold `dataclass` and `Path`):

```python


@dataclass(frozen=True)
class RunGit:
    """Run git once in the repository at `repo`, an absolute path, with `argv`: the arguments after `-C <repo>`, each one
    argument, with no shell and no lock."""

    repo: Path
    argv: tuple[str, ...]


@dataclass(frozen=True)
class CheckRef:
    """Ask whether `ref` resolves in the repository at `repo`, an absolute path, with no lock."""

    repo: Path
    ref: str


@dataclass(frozen=True)
class RefreshRepository:
    """Under the git lock of the repository at `repo`, an absolute path: fetch `origin` when it is one of its remotes,
    then prune its worktree records."""

    repo: Path


@dataclass(frozen=True)
class EnsureWorktree:
    """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, a missing branch cut
    from `base`; with `fast_forward`, local `base` is first fast-forwarded to `origin/<base>` when that loses nothing."""

    branch: str
    base: str
    worktree: Path
    repo_dir: Path
    fast_forward: bool = False


@dataclass(frozen=True)
class MergeTip:
    """Merge `tip` into `integration_branch`, checked out at `worktree` of the repository at `repo_dir` (made from
    `base_branch` when missing); a conflict is left in progress for a resolver."""

    repo_dir: Path
    worktree: Path
    integration_branch: str
    base_branch: str
    tip: str


@dataclass(frozen=True)
class MeasureMerge:
    """Read what git says about the merge in `worktree`, changing nothing."""

    worktree: Path
```

Append to `unlit/modules/workflow/contract/results.py`:

```python


@dataclass(frozen=True)
class StepRefused:
    """An input was refused before git ran; `message` names the input and why."""

    message: str


@dataclass(frozen=True)
class GitFailed:
    """A git command exited non-zero or could not start, and nothing after it ran. `message` holds git's message, the
    arguments and the exit code; `exit_code` is git's exit code, `None` when git could not start."""

    message: str
    exit_code: int | None


@dataclass(frozen=True)
class RepositoryBusy:
    """The repository's git lock was not obtained within its wait, and nothing that needed it ran. `repo` is the
    repository as the lock was asked for it; `message` says why."""

    repo: str
    message: str


@dataclass(frozen=True)
class MergeInProgress:
    """A merge is already in progress in `worktree`, so no new merge started; `message` tells a human to finish it,
    commit, and relaunch."""

    worktree: str
    message: str


@dataclass(frozen=True)
class GitRan:
    """Git exited 0; `stdout` is its whole output, untouched, its trailing newline kept."""

    stdout: str


RunGitResult = GitRan | GitFailed | StepRefused
"""What running one git command answers."""


@dataclass(frozen=True)
class RefChecked:
    """Whether the ref resolves: `exists` true on git's exit 0, false on its exit 1."""

    exists: bool


CheckRefResult = RefChecked | GitFailed | StepRefused
"""What checking a ref answers."""


@dataclass(frozen=True)
class RepositoryRefreshed:
    """Every refresh command ran; `fetched` says whether `origin` was fetched."""

    fetched: bool


RefreshRepositoryResult = RepositoryRefreshed | GitFailed | RepositoryBusy | StepRefused
"""What refreshing a repository answers."""


@dataclass(frozen=True)
class WorktreeEnsured:
    """The worktree exists: `branch` and `worktree` as used (the path's text stripped), whether the branch and the
    worktree existed before, whether it was `created` now, `commit_count` the commits on its `HEAD` not on the base, and
    whether the base was fast-forwarded."""

    branch: str
    worktree: str
    branch_existed: bool
    worktree_existed: bool
    created: bool
    commit_count: int
    base_fast_forwarded: bool


EnsureWorktreeResult = WorktreeEnsured | StepRefused | GitFailed | RepositoryBusy
"""What ensuring a worktree answers."""


@dataclass(frozen=True)
class TipMerged:
    """The merge ran or was a no-op: `created` whether the integration worktree was made now; `conflict` whether git
    stopped on a conflict, left in progress, with the unmerged `files` in git's order and `detail` the first line of git's
    message; `merged` the tip as given, `None` on a conflict; `already_merged` whether the tip was already merged."""

    created: bool
    conflict: bool
    files: tuple[str, ...]
    merged: str | None
    already_merged: bool
    detail: str


MergeTipResult = TipMerged | MergeInProgress | StepRefused | GitFailed | RepositoryBusy
"""What merging a tip answers."""


@dataclass(frozen=True)
class MergeMeasured:
    """What git says about the merge: whether one is in progress, the porcelain `status` untouched, and the touched files
    that still hold both conflict-marker lines, in git's order."""

    merge_in_progress: bool
    status: str
    marked_files: tuple[str, ...]


MeasureMergeResult = MergeMeasured | GitFailed
"""What measuring a merge answers."""
```

Replace `unlit/modules/workflow/contract/__init__.py` with:

```python
from unlit.modules.workflow.contract.commands import (
    AgentSettings,
    CheckRef,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    WalkSubtask,
)
from unlit.modules.workflow.contract.results import (
    CheckpointMismatched,
    CheckRefResult,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MeasureMergeResult,
    MergeInProgress,
    MergeMeasured,
    MergeTipResult,
    RefChecked,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGitResult,
    StepRefused,
    SubtaskWalked,
    TipMerged,
    WalkBusy,
    WalkRefused,
    WalkSubtaskResult,
    WorktreeEnsured,
)
from unlit.modules.workflow.domain.published import (
    Adoption,
    Card,
    CheckpointRecord,
    HarnessAssignment,
    RunPlace,
    SavedCheckpoint,
    SubtaskFacts,
    SubtaskStatus,
    SubtaskSummary,
)

__all__ = [
    "AgentSettings",
    "WalkSubtask",
    "SubtaskWalked",
    "WalkRefused",
    "CheckpointMismatched",
    "WalkBusy",
    "WalkSubtaskResult",
    "RunGit",
    "CheckRef",
    "RefreshRepository",
    "EnsureWorktree",
    "MergeTip",
    "MeasureMerge",
    "StepRefused",
    "GitFailed",
    "RepositoryBusy",
    "MergeInProgress",
    "GitRan",
    "RunGitResult",
    "RefChecked",
    "CheckRefResult",
    "RepositoryRefreshed",
    "RefreshRepositoryResult",
    "WorktreeEnsured",
    "EnsureWorktreeResult",
    "TipMerged",
    "MergeTipResult",
    "MergeMeasured",
    "MeasureMergeResult",
    "Adoption",
    "Card",
    "CheckpointRecord",
    "HarnessAssignment",
    "RunPlace",
    "SavedCheckpoint",
    "SubtaskFacts",
    "SubtaskStatus",
    "SubtaskSummary",
]
```

If `uv run ruff check` reorders the import names (rule `I`), run `uv run ruff check --fix` on the file and keep its order.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/contract -q`
Expected: PASS.

Then: `uv run ruff check`. Expected: clean. Do not run `xarch check --strict` or the full `uv run pytest -q` yet: until
Task 4 the six new `*Result` unions lack their `test_<use_case>.py` files and the `scenario-coverage` guard (run by
`tests/architecture/test_rules.py`) reports them. The full gates run at Task 4, Step 3.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/contract tests/modules/workflow/contract
git commit -m "feat(workflow): contract of the git and merge step use cases"
```

---

### Task 3: `RepositoryGitService`, the new controller constructor, and `run_git`, `check_ref`, `refresh_repository`

**Files:**
- Create: `unlit/modules/workflow/application/services/repository_git_service.py`
- Modify: `unlit/modules/workflow/application/controller.py` (whole file)
- Modify: `tests/modules/workflow/application/helpers.py` (imports; `walk_parts` at l. 99-150; new `step_parts` after it; module docstring l. 1-2)
- Modify: `tests/modules/workflow/walk_rig.py` (imports l. 55-65; `controller()` l. 467-478)
- Test (create): `tests/modules/workflow/application/test_run_git.py`, `test_check_ref.py`, `test_refresh_repository.py`

**Interfaces:**
- Consumes: Task 1's `required_repo`, `required_argv`, `required_ref`, `has_origin`; Task 2's `RunGit`, `CheckRef`,
  `RefreshRepository`, `GitRan`, `RefChecked`, `RepositoryRefreshed`, `StepRefused`, `GitFailed`, `RepositoryBusy` and
  the three unions. Existing: `GitPort.run(argv) -> str`, `RepositoryLock.held(repo) -> AbstractContextManager[None]`,
  `GitError(message, *, argv, exit_code)`, `RepositoryLockTimeoutError(reason, *, repo)` (`.repo`).
- Produces:
  - `RepositoryGitService(git: GitPort, lock: RepositoryLock)` with `run(repo: object, argv: Sequence[str]) -> str`,
    `ref_exists(repo: object, ref: object) -> bool`, `refresh(repo: object) -> bool`.
  - `WorkflowController(walk: WalkService, *, worktree: WorktreeService, integrate: IntegrateService,
    merge_gate: MergeGateService, repository: RepositoryGitService)`; methods `run_git(cmd: RunGit) -> RunGitResult`,
    `check_ref(cmd: CheckRef) -> CheckRefResult`, `refresh_repository(cmd: RefreshRepository) -> RefreshRepositoryResult`.
  - Test helper `step_parts(answers: dict | None = None, files: FakeFiles | None = None, busy: tuple[str, ...] = ()) -> Walk`
    in `tests/modules/workflow/application/helpers.py` (Task 4 uses it); `walk_parts(..., lock: FakeRepositoryLock | None = None)`.

- [ ] **Step 1: Write the failing test**

Create the three files below (each guard-required: one file per `*Result` union, a `given, when, then` table, literal
variant constructors in `then`).

`tests/modules/workflow/application/test_run_git.py`:

```python
"""Integration: one git command run in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.helpers import step_parts
from unlit.modules.workflow.contract import GitFailed, GitRan, RunGit, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = "/abs/repo"
HEAD = ("symbolic-ref", "--quiet", "--short", "HEAD")
HEAD_ARGV = ("-C", REPO, *HEAD)
LOG = ("log", "-1", "--format=%H %s")
LOG_ARGV = ("-C", REPO, *LOG)
NO_HEAD = GitError("no output", argv=list(HEAD_ARGV), exit_code=1)
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(HEAD_ARGV),
                            exit_code=128)
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(HEAD_ARGV), exit_code=None)

RUN_GIT = [
    pytest.param({HEAD_ARGV: "main\n"}, RunGit(Path(REPO), HEAD), GitRan("main\n"), [HEAD_ARGV],
                 id="git exiting 0 answers its whole stdout with the trailing newline kept"),
    pytest.param({LOG_ARGV: f"{'1' * 40} first commit\n"}, RunGit(Path(REPO), LOG), GitRan(f"{'1' * 40} first commit\n"), [LOG_ARGV],
                 id="an argument holding a space reaches git as one argument"),
    pytest.param({HEAD_ARGV: NO_HEAD}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_HEAD), 1), [HEAD_ARGV],
                 id="git exiting 1 is a git failure carrying exit code 1"),
    pytest.param({HEAD_ARGV: NOT_A_REPOSITORY}, RunGit(Path(REPO), HEAD), GitFailed(str(NOT_A_REPOSITORY), 128), [HEAD_ARGV],
                 id="git exiting 128 is a git failure carrying exit code 128"),
    pytest.param({HEAD_ARGV: NO_GIT}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_GIT), None), [HEAD_ARGV],
                 id="git that cannot start is a git failure with no exit code"),
    pytest.param({}, RunGit(Path("rel/repo"), HEAD),
                 StepRefused("run_git needs an absolute path for repo, got PosixPath('rel/repo')"), [],
                 id="a relative repo is refused before git runs"),
    pytest.param({}, RunGit(Path("  "), HEAD), StepRefused("run_git needs an absolute path for repo, got PosixPath('  ')"), [],
                 id="a blank repo is refused before git runs"),
    pytest.param({}, RunGit(Path(REPO), ()), StepRefused("run_git needs at least one git argument, got ()"), [],
                 id="no git argument is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", RUN_GIT)
def test_run_git(given, when, then, calls):
    parts = step_parts(given)

    assert (parts.controller.run_git(when), [tuple(call) for call in parts.git.calls]) == (then, calls)
```

`tests/modules/workflow/application/test_check_ref.py`:

```python
"""Integration: a ref probe in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.helpers import step_parts
from unlit.modules.workflow.contract import CheckRef, GitFailed, RefChecked, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = "/abs/repo"
VERIFY = ("-C", REPO, "rev-parse", "--verify", "--quiet", "refs/heads/main")
MAIN_ABSENT = GitError("no output", argv=list(VERIFY), exit_code=1)
VERIFY_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(VERIFY), exit_code=128)
VERIFY_NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(VERIFY), exit_code=None)

CHECK_REF = [
    pytest.param({VERIFY: f"{'1' * 40}\n"}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(True), [VERIFY],
                 id="a ref that resolves exists"),
    pytest.param({VERIFY: MAIN_ABSENT}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(False), [VERIFY],
                 id="a ref git answers exit 1 for does not exist"),
    pytest.param({VERIFY: VERIFY_BROKE}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_BROKE), 128), [VERIFY],
                 id="a broken repository is a git failure never read as absent"),
    pytest.param({VERIFY: VERIFY_NO_GIT}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_NO_GIT), None), [VERIFY],
                 id="git that cannot start is a git failure never read as absent"),
    pytest.param({}, CheckRef(Path(REPO), "  "), StepRefused("check_ref needs a non-empty ref, got '  '"), [],
                 id="a blank ref is refused before git runs"),
    pytest.param({}, CheckRef(Path("repo"), "refs/heads/main"),
                 StepRefused("check_ref needs an absolute path for repo, got PosixPath('repo')"), [],
                 id="a relative repo is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", CHECK_REF)
def test_check_ref(given, when, then, calls):
    parts = step_parts(given)

    assert (parts.controller.check_ref(when), [tuple(call) for call in parts.git.calls]) == (then, calls)
```

`tests/modules/workflow/application/test_refresh_repository.py`:

```python
"""Integration: a repository refresh under its git lock, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.helpers import step_parts
from unlit.modules.workflow.contract import GitFailed, RefreshRepository, RepositoryBusy, RepositoryRefreshed, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = "/abs/repo"
REMOTE = ("-C", REPO, "remote")
FETCH = ("-C", REPO, "fetch", "origin")
PRUNE = ("-C", REPO, "worktree", "prune")
LOCK = ("lock", REPO)
UNLOCK = ("unlock", REPO)
REMOTE_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(REMOTE), exit_code=128)
FETCH_BROKE = GitError("fatal: unable to access 'https://example.invalid/repo.git/': Could not resolve host", argv=list(FETCH),
                       exit_code=128)
PRUNE_BROKE = GitError("error: could not lock config file .git/config", argv=list(PRUNE), exit_code=255)
BUSY_MESSAGE = f"the git lock of {REPO} is held by another holder"

REFRESH = [
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(True),
                 [LOCK, REMOTE, FETCH, PRUNE, UNLOCK], id="a repository with origin is fetched and pruned under one lock hold"),
    pytest.param({REMOTE: "upstream\norigin\n", FETCH: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)),
                 RepositoryRefreshed(True), [LOCK, REMOTE, FETCH, PRUNE, UNLOCK], id="origin among other remotes is fetched"),
    pytest.param({REMOTE: "upstream\norigin-mirror\n", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(False),
                 [LOCK, REMOTE, PRUNE, UNLOCK], id="remotes that are not exactly origin are never fetched"),
    pytest.param({REMOTE: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(False),
                 [LOCK, REMOTE, PRUNE, UNLOCK], id="a repository with no remote is only pruned"),
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: ""}, (REPO,), RefreshRepository(Path(REPO)),
                 RepositoryBusy(REPO, BUSY_MESSAGE), [], id="a busy lock is reported and no git runs"),
    pytest.param({REMOTE: "origin\n", FETCH: FETCH_BROKE, PRUNE: ""}, (), RefreshRepository(Path(REPO)),
                 GitFailed(str(FETCH_BROKE), 128), [LOCK, REMOTE, FETCH, UNLOCK],
                 id="a failing fetch is reported with no prune and the lock released"),
    pytest.param({REMOTE: REMOTE_BROKE}, (), RefreshRepository(Path(REPO)), GitFailed(str(REMOTE_BROKE), 128),
                 [LOCK, REMOTE, UNLOCK], id="a failing remote listing is reported and nothing after it runs"),
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: PRUNE_BROKE}, (), RefreshRepository(Path(REPO)),
                 GitFailed(str(PRUNE_BROKE), 255), [LOCK, REMOTE, FETCH, PRUNE, UNLOCK],
                 id="a failing prune is reported and the lock released"),
    pytest.param({}, (), RefreshRepository(Path("repo")),
                 StepRefused("refresh_repository needs an absolute path for repo, got PosixPath('repo')"), [],
                 id="a relative repo is refused before the lock or git"),
]


@pytest.mark.parametrize("given, busy, when, then, calls", REFRESH)
def test_refresh_repository(given, busy, when, then, calls):
    parts = step_parts(given, busy=busy)

    assert (parts.controller.refresh_repository(when), [tuple(call) for call in parts.git.calls]) == (then, calls)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_refresh_repository.py -q`
Expected: FAIL at collection with `ImportError: cannot import name 'step_parts' from 'tests.modules.workflow.application.helpers'`.

- [ ] **Step 3: Write the service**

Create `unlit/modules/workflow/application/services/repository_git_service.py`:

```python
from collections.abc import Sequence

from unlit.modules.workflow.application.logic.repository_git import has_origin, required_argv, required_ref, required_repo
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError


class RepositoryGitService:
    """Runs git in a repository: one command, a ref probe, or a refresh under the repository's git lock."""

    def __init__(self, git: GitPort, lock: RepositoryLock) -> None:
        self._git = git
        self._lock = lock

    def run(self, repo: object, argv: Sequence[str]) -> str:
        """Run `git -C <repo> <argv...>` once, with no lock, and return git's whole stdout untouched. `repo` must be an
        absolute path (its text is stripped) and `argv` must hold at least one argument, else `ValueError`
        (`run_git needs an absolute path for repo, got <repo!r>` or `run_git needs at least one git argument, got ()`)
        before git runs. A `GitError` propagates as it is."""
        path = required_repo(repo, "run_git")
        return self._git.run(["-C", path, *required_argv(argv)])

    def ref_exists(self, repo: object, ref: object) -> bool:
        """Whether `ref` resolves in the repository at `repo`, by `git -C <repo> rev-parse --verify --quiet <ref>`, with no
        lock: `True` on exit 0, `False` on exit 1; any other `GitError` propagates. A `repo` that is not an absolute path
        or a blank `ref` raises `ValueError` (`check_ref needs an absolute path for repo, got <repo!r>` or
        `check_ref needs a non-empty ref, got <ref!r>`) before git runs."""
        path = required_repo(repo, "check_ref")
        name = required_ref(ref)
        try:
            self._git.run(["-C", path, "rev-parse", "--verify", "--quiet", name])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def refresh(self, repo: object) -> bool:
        """Inside one hold of the repository's git lock: `git -C <repo> remote`; `git -C <repo> fetch origin` only when
        `origin` is exactly one of its entries; then `git -C <repo> worktree prune`. Returns whether the fetch ran.

        A `repo` that is not an absolute path raises `ValueError` (`refresh_repository needs an absolute path for repo,
        got <repo!r>`) before the lock is taken. A `RepositoryLockTimeoutError` propagates before any git command runs.
        A `GitError` propagates as it is, no later command runs, and the lock is released."""
        path = required_repo(repo, "refresh_repository")
        with self._lock.held(path):
            fetched = has_origin(self._git.run(["-C", path, "remote"]))
            if fetched:
                self._git.run(["-C", path, "fetch", "origin"])
            self._git.run(["-C", path, "worktree", "prune"])
        return fetched
```

- [ ] **Step 4: Write the controller (whole file)**

Replace `unlit/modules/workflow/application/controller.py` with the version below. It already holds the three methods
Task 4 tests (`ensure_worktree`, `merge_tip`, `measure_merge`): they share the constructor and the error mapping, and
Task 4 adds their tests; writing the file once avoids editing the same import block twice.

```python
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.walk_service import WalkService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import (
    CheckpointMismatched,
    CheckRef,
    CheckRefResult,
    EnsureWorktree,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MeasureMerge,
    MeasureMergeResult,
    MergeInProgress,
    MergeMeasured,
    MergeTip,
    MergeTipResult,
    RefChecked,
    RefreshRepository,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    RunGitResult,
    StepRefused,
    SubtaskWalked,
    TipMerged,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
    WorktreeEnsured,
)
from unlit.modules.workflow.domain.errors import (
    CheckpointMismatch,
    EngineError,
    GitError,
    JournalBusy,
    MergeInProgressError,
    RepositoryLockTimeoutError,
)


class WorkflowController:
    """The workflow module's use cases."""

    def __init__(
        self,
        walk: WalkService,
        *,
        worktree: WorktreeService,
        integrate: IntegrateService,
        merge_gate: MergeGateService,
        repository: RepositoryGitService,
    ) -> None:
        self._walk = walk
        self._worktree = worktree
        self._integrate = integrate
        self._merge_gate = merge_gate
        self._repository = repository

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        """Walk one subtask through its workflow to an end.

        `SubtaskWalked` with the summary when the walk ended `done`, `escalated` or `stopped`. `WalkRefused` with the
        phase at fault (or `None`) and the message for a wiring or workflow fault (an extra key the engine owns, a
        document path that cannot be resolved, a missing runner, an unresolvable input): nothing more recorded.
        `CheckpointMismatched` when `cmd.resume_from` was saved under another digest of the workflow: nothing run or
        recorded. `WalkBusy` when a journal write gave up: the walk's stop triggered when it has one, nothing more
        written. A `BaseException` that is not an `Exception` propagates.
        """
        try:
            return SubtaskWalked(self._walk.walk(cmd))
        except EngineError as error:
            return WalkRefused(error.phase, str(error))
        except CheckpointMismatch as error:
            return CheckpointMismatched(str(error))
        except JournalBusy as error:
            return WalkBusy(str(error))

    def run_git(self, cmd: RunGit) -> RunGitResult:
        """Run `git -C <repo> <argv...>` once, with no lock and no shell.

        `GitRan` with git's whole stdout, untouched, when git exited 0. `GitFailed` with the error's text and git's exit
        code (`None` when git could not start) when git exited non-zero or could not start. `StepRefused` when `repo` is
        not an absolute path or `argv` is empty: git does not run. Any other exception propagates."""
        try:
            return GitRan(self._repository.run(cmd.repo, cmd.argv))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)

    def check_ref(self, cmd: CheckRef) -> CheckRefResult:
        """Ask whether `ref` resolves, by `git -C <repo> rev-parse --verify --quiet <ref>`, with no lock.

        `RefChecked(True)` on git's exit 0, `RefChecked(False)` on its exit 1. `GitFailed` for any other git failure
        (a broken repository, git not startable), never read as absent. `StepRefused` when `repo` is not an absolute path
        or `ref` is blank: git does not run. Any other exception propagates."""
        try:
            return RefChecked(self._repository.ref_exists(cmd.repo, cmd.ref))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)

    def refresh_repository(self, cmd: RefreshRepository) -> RefreshRepositoryResult:
        """Under one hold of the repository's git lock: list its remotes, fetch `origin` when it is exactly one of them,
        then prune its worktree records.

        `RepositoryRefreshed` saying whether the fetch ran, when every command ran. `RepositoryBusy` when the lock's wait
        ran out: no git command ran. `GitFailed` when a command failed: no later command ran, the lock released.
        `StepRefused` when `repo` is not an absolute path: no lock taken, no git run. Any other exception propagates."""
        try:
            return RepositoryRefreshed(self._repository.refresh(cmd.repo))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))

    def ensure_worktree(self, cmd: EnsureWorktree) -> EnsureWorktreeResult:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`, as
        `WorktreeService.ensure` does, with `fast_forward` as given.

        `WorktreeEnsured` with what the worktree step reported; `base_fast_forwarded` false unless the base moved.
        `StepRefused` with the step's message for a blank `branch` or `base`, or a `worktree` or `repo_dir` that is not
        an absolute path: git does not run. `GitFailed` when a git command failed. `RepositoryBusy` when the
        repository's lock wait ran out. Any other exception propagates."""
        try:
            report = self._worktree.ensure(cmd.branch, cmd.base, cmd.worktree, cmd.repo_dir, cmd.fast_forward)
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))
        return WorktreeEnsured(
            branch=report["branch"],
            worktree=report["worktree"],
            branch_existed=report["branch_existed"],
            worktree_existed=report["worktree_existed"],
            created=report["created"],
            commit_count=report["commit_count"],
            base_fast_forwarded=report.get("base_fast_forwarded", False),
        )

    def merge_tip(self, cmd: MergeTip) -> MergeTipResult:
        """Merge `tip` into `integration_branch` at `worktree`, as `IntegrateService.merge_tip` does.

        `TipMerged` with what the merge step reported, `files` as a tuple in git's order; a conflict is a `TipMerged`
        with `conflict` true, the merge left in progress for a resolver. `MergeInProgress` with the worktree and the
        message telling a human to finish it, when a merge was already in progress: nothing ran. `StepRefused` with the
        step's message for a blank name or a path that is not absolute: git does not run. `GitFailed` for any other git
        failure. `RepositoryBusy` when the lock wait of the worktree step ran out. Any other exception propagates."""
        try:
            report = self._integrate.merge_tip(cmd.repo_dir, cmd.worktree, cmd.integration_branch, cmd.base_branch, cmd.tip)
        except MergeInProgressError as error:
            return MergeInProgress(error.worktree, str(error))
        except ValueError as error:
            return StepRefused(str(error))
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        except RepositoryLockTimeoutError as error:
            return RepositoryBusy(error.repo, str(error))
        return TipMerged(
            created=report["created"],
            conflict=report["conflict"],
            files=tuple(report["files"]),
            merged=report["merged"],
            already_merged=report["already_merged"],
            detail=report["detail"],
        )

    def measure_merge(self, cmd: MeasureMerge) -> MeasureMergeResult:
        """Read what git says about the merge in `worktree`, as `MergeGateService.measure_merge` does, changing nothing.

        `MergeMeasured` with whether a merge is in progress, the porcelain status untouched and the marked files as a
        tuple in git's order. `GitFailed` when a git command failed. An `OSError` reading a touched file, and any other
        exception, propagates."""
        try:
            report = self._merge_gate.measure_merge(cmd.worktree)
        except GitError as error:
            return GitFailed(str(error), error.exit_code)
        return MergeMeasured(
            merge_in_progress=report["merge_in_progress"],
            status=report["status"],
            marked_files=tuple(report["marked_files"]),
        )
```

Run `uv run ruff check --fix unlit/modules/workflow/application/controller.py` if `ruff` reorders the import names.

- [ ] **Step 5: Update the two test-side constructions and add `step_parts`**

In `tests/modules/workflow/application/helpers.py`:

1. Replace the module docstring (l. 1-2) with:

```python
"""The workflow controller built over fakes, for the walk-subtask use case and for the git and merge step use cases, and
the commands and checkpoints their tests send."""
```

2. Add these imports next to the existing service imports (keep `ruff`'s order; `uv run ruff check --fix` sorts them):

```python
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
```

3. Change the signature and the docstring of `walk_parts` (l. 99-106) to:

```python
def walk_parts(
    engine: FakeSubtaskEngine | None = None,
    git: FakeGitPort | None = None,
    files: FakeFiles | None = None,
    lock: FakeRepositoryLock | None = None,
) -> Walk:
    """The controller over fakes: `engine` by default answers `echo_warnings`; `git` by default answers nothing (any
    command is a test bug); `files` by default holds the folder `WT`, so a resume keeps its worktree; `lock` by default
    journals into a list of its own and is never busy. `built` holds, in order, what each per-walk service was built
    for: `("agent_runner", settings, stop)`, `("checkpoints", run)` and `("steps", settings)`."""
```

4. In its body, replace `lock = FakeRepositoryLock()` with:

```python
    lock = FakeRepositoryLock() if lock is None else lock
```

5. Replace the end of `walk_parts` (from `service = WalkService(` to `return Walk(service, WorkflowController(service), engine, git, files, built)`) with:

```python
    worktree = WorktreeService(git, files, lock, StaleBaseService(git, lock))
    service = WalkService(
        engine=engine,
        workflows=declared().service,
        worktree=worktree,
        files=files,
        repo_docs=FakeRepoDocReader({Path(REPO): REPO_DOCS}),
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
    )
    controller = WorkflowController(
        service,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=MergeGateService(git, files),
        repository=RepositoryGitService(git, lock),
    )
    return Walk(service, controller, engine, git, files, built)


def step_parts(
    answers: dict[tuple[str, ...], object] | None = None, files: FakeFiles | None = None, busy: tuple[str, ...] = ()
) -> Walk:
    """The controller over fakes for the git and merge step use cases: git answers `answers` (any other command is a test
    bug); the lock journals each hold into `git.calls`, interleaved with the git argvs, and holds each of `busy` as held by
    another holder; `files` by default holds nothing."""
    git = FakeGitPort(answers or {})
    files = FakeFiles() if files is None else files
    return walk_parts(git=git, files=files, lock=FakeRepositoryLock(journal=git.calls, busy=busy))
```

In `tests/modules/workflow/walk_rig.py`:

1. Add next to the existing service imports (l. 55-65):

```python
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
```

(`MergeGateService` is already imported there.)

2. In `controller()` replace the block from `service = WalkService(` to `return WorkflowController(service)` with:

```python
        worktree = WorktreeService(self.git, self.files, lock, StaleBaseService(self.git, lock))
        service = WalkService(
            engine=PygentsEngine(),
            workflows=declared_over(self.git, self.files, self.board, self.runner, self.logs),
            worktree=worktree,
            files=self.files,
            repo_docs=FakeRepoDocReader({Path(REPO): {}}),
            agent_runner=agent_runner,
            checkpoints=checkpoints,
            steps=steps,
            clock=self.clock,
        )
        return WorkflowController(
            service,
            worktree=worktree,
            integrate=IntegrateService(self.git, worktree),
            merge_gate=MergeGateService(self.git, self.files),
            repository=RepositoryGitService(self.git, lock),
        )
```

Then check that nothing else builds the controller: `grep -rn "WorkflowController(" unlit tests`. Expected: only
`helpers.py` and `walk_rig.py` (and the class itself). `unlit/bootstrap/` must not appear; if it does, stop and report,
since this card must not touch it.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_refresh_repository.py -q`
Expected: PASS (8 + 6 + 9 rows).

Run: `uv run pytest tests/modules/workflow -q`
Expected: PASS (the walk tests still pass over the new constructor).

Then `uv run ruff check`. Expected: clean. Do not run `xarch check --strict` or the full `uv run pytest -q` here: the
`scenario-coverage` guard still reports `EnsureWorktreeResult`, `MergeTipResult` and `MeasureMergeResult` for lack of their
test files, which Task 4 writes. Any `strict:` finding about the three Task 3 unions or any other rule is fixed now by its
`fix:` line; run `uv run xarch check --strict` to read it and expect only those three `scenario-coverage` lines.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/repository_git_service.py unlit/modules/workflow/application/controller.py \
  tests/modules/workflow/application/helpers.py tests/modules/workflow/walk_rig.py \
  tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_check_ref.py \
  tests/modules/workflow/application/test_refresh_repository.py
git commit -m "feat(workflow): run_git, check_ref and refresh_repository use cases"
```

---

### Task 4: `ensure_worktree`, `merge_tip` and `measure_merge` through the controller

**Files:**
- Test (create): `tests/modules/workflow/application/test_ensure_worktree.py`, `test_merge_tip.py`, `test_measure_merge.py`
- No production change: the three controller methods landed in Task 3, Step 4. If Step 2 below shows any row
  failing, fix the controller method, not the test.

**Interfaces:**
- Consumes: `step_parts(answers, files, busy) -> Walk` (Task 3, `tests/modules/workflow/application/helpers.py`);
  `WorkflowController.ensure_worktree/merge_tip/measure_merge` (Task 3); Task 2's `EnsureWorktree`, `MergeTip`,
  `MeasureMerge`, `WorktreeEnsured`, `TipMerged`, `MergeMeasured`, `StepRefused`, `GitFailed`, `RepositoryBusy`,
  `MergeInProgress`. Existing answer builders in `tests/modules/workflow/application/services/worktree_answers.py` and
  `integrate_answers.py` (both use `REPO = "/abs/repo"`, `WT = "/abs/wt"`).
- Produces: nothing later tasks use.

- [ ] **Step 1: Write the test**

Create the three files below. Each `then` cell is a literal variant constructor (the `scenario-coverage` guard refuses a
helper call there); the positional fields of `WorktreeEnsured` are `branch, worktree, branch_existed, worktree_existed,
created, commit_count, base_fast_forwarded` and of `TipMerged` `created, conflict, files, merged, already_merged, detail`.

`tests/modules/workflow/application/test_ensure_worktree.py`:

```python
"""Integration: making sure a worktree exists, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import step_parts
from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BEHIND,
    BRANCH,
    LIST,
    NEW,
    NO_ORIGIN,
    ONLY_REPO_LISTING,
    PROBE,
    REFS,
    REPO,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from tests.modules.workflow.application.services.worktree_answers import merge as fast_forward_merge
from tests.modules.workflow.application.services.worktree_answers import status as checkout_status
from unlit.modules.workflow.contract import EnsureWorktree, GitFailed, RepositoryBusy, StepRefused, WorktreeEnsured
from unlit.modules.workflow.domain.errors import GitError

ON_DISK = [Path(REPO)]
CHECKED_OUT = [Path(REPO), Path(WT)]
BUSY_MESSAGE = f"the git lock of {REPO} is held by another holder"

FRESH_ADD = add(WT, "-b", BRANCH, BASE)
FRESH = {REFS: refs(BASE), LIST: ONLY_REPO_LISTING, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"}
LIVE = {REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE), (WT, BRANCH)), PROBE: NO_ORIGIN, rev_list(): "2\n"}
BEHIND_FRESH = {REFS: refs(BASE), LIST: ONLY_REPO_LISTING, PROBE: f"{NEW}\n", add(WT, "-b", BRANCH, "origin/main"): "",
                rev_list("origin/main"): "0\n", **BEHIND, checkout_status(): "", fast_forward_merge(): ""}
ADD_REFUSED = GitError(f"fatal: '{WT}' already exists", argv=list(FRESH_ADD), exit_code=128)


def ensure(**changes: object) -> EnsureWorktree:
    return EnsureWorktree(**({"branch": BRANCH, "base": BASE, "worktree": Path(WT), "repo_dir": Path(REPO)} | changes))


ENSURE = [
    pytest.param(FRESH, ON_DISK, (), ensure(), WorktreeEnsured(BRANCH, WT, False, False, True, 0, False),
                 id="a new worktree is created and reported"),
    pytest.param(LIVE, CHECKED_OUT, (), ensure(), WorktreeEnsured(BRANCH, WT, True, True, False, 2, False),
                 id="an existing worktree is reused and reported"),
    pytest.param(BEHIND_FRESH, ON_DISK, (), ensure(fast_forward=True), WorktreeEnsured(BRANCH, WT, False, False, True, 0, True),
                 id="a stale base fast-forwarded on request is reported"),
    pytest.param(BEHIND_FRESH, ON_DISK, (), ensure(), WorktreeEnsured(BRANCH, WT, False, False, True, 0, False),
                 id="a stale base is left alone unless fast-forwarding is asked for"),
    pytest.param({}, ON_DISK, (), ensure(branch="  "), StepRefused("worktree.ensure needs a non-empty branch name, got '  '"),
                 id="a blank branch is refused with the step's message"),
    pytest.param(FRESH, ON_DISK, (REPO,), ensure(), RepositoryBusy(REPO, BUSY_MESSAGE), id="a busy lock is reported"),
    pytest.param({**FRESH, FRESH_ADD: ADD_REFUSED}, ON_DISK, (), ensure(), GitFailed(str(ADD_REFUSED), 128),
                 id="a failing worktree add is a git failure"),
]


@pytest.mark.parametrize("given, folders, busy, when, then", ENSURE)
def test_ensure_worktree(given, folders, busy, when, then):
    assert step_parts(given, FakeFiles(folders=folders), busy).controller.ensure_worktree(when) == then
```

`tests/modules/workflow/application/test_merge_tip.py`:

```python
"""Integration: merging a story tip into the integration branch, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import step_parts
from tests.modules.workflow.application.services.integrate_answers import (
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    TIP,
    TIP_B,
    absent,
    ancestry,
    merge,
    merge_head,
    registered,
    unmerged,
    unregistered,
)
from tests.modules.workflow.application.services.worktree_answers import BASE, REPO, WT
from unlit.modules.workflow.contract import GitFailed, MergeInProgress, MergeTip, RepositoryBusy, StepRefused, TipMerged
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError

ON_DISK = [Path(REPO)]
CHECKED_OUT = [Path(REPO), Path(WT)]
BUSY_MESSAGE = f"the git lock of {REPO} is held by another holder"

CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B)), exit_code=1)
LOCAL_EDITS = GitError(
    "error: Your local changes to the following files would be overwritten by merge:\n\tb.js\nPlease commit your changes or "
    "stash them before you merge.\nAborting", argv=list(merge(TIP_B)), exit_code=2,
)


def merge_command(**changes: object) -> MergeTip:
    fields = {"repo_dir": Path(REPO), "worktree": Path(WT), "integration_branch": INTEGRATION, "base_branch": BASE, "tip": TIP}
    return MergeTip(**(fields | changes))


MERGES = [
    pytest.param({**unregistered(), ancestry(): absent(ancestry()), merge(): MERGED}, ON_DISK, (), merge_command(),
                 TipMerged(True, False, (), TIP, False, ""), id="a clean merge reports the tip merged"),
    pytest.param({**registered(), ancestry(): ""}, CHECKED_OUT, (), merge_command(),
                 TipMerged(False, False, (), TIP, True, ""), id="a tip already merged is the no-op"),
    pytest.param({**registered(), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): CONFLICT, unmerged(): "a.js\n"},
                 CHECKED_OUT, (), merge_command(tip=TIP_B),
                 TipMerged(False, True, ("a.js",), None, False, "Auto-merging a.js"),
                 id="a conflict is a merge left in progress and not a failure"),
    pytest.param({**registered(), merge_head(): f"{MERGE_HEAD_SHA}\n"}, CHECKED_OUT, (), merge_command(),
                 MergeInProgress(WT, str(MergeInProgressError(WT))), id="a merge already in progress is reported for a human"),
    pytest.param({}, ON_DISK, (), merge_command(tip="  "), StepRefused("merge_tip needs a non-empty tip ref, got '  '"),
                 id="a blank tip is refused before git runs"),
    pytest.param({**registered(), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): LOCAL_EDITS, unmerged(): ""},
                 CHECKED_OUT, (), merge_command(tip=TIP_B), GitFailed(str(LOCAL_EDITS), 2),
                 id="a merge refused with no unmerged file is a git failure"),
    pytest.param(unregistered(), ON_DISK, (REPO,), merge_command(), RepositoryBusy(REPO, BUSY_MESSAGE),
                 id="a busy lock while making the worktree is reported"),
]


@pytest.mark.parametrize("given, folders, busy, when, then", MERGES)
def test_merge_tip(given, folders, busy, when, then):
    assert step_parts(given, FakeFiles(folders=folders), busy).controller.merge_tip(when) == then
```

`tests/modules/workflow/application/test_measure_merge.py`:

```python
"""Integration: measuring the merge in a worktree, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import step_parts
from tests.modules.workflow.application.services.integrate_answers import MARKED, PLAIN, finished, held, in_progress
from tests.modules.workflow.application.services.integrate_answers import status as merge_status
from tests.modules.workflow.application.services.worktree_answers import WT
from unlit.modules.workflow.contract import GitFailed, MeasureMerge, MergeMeasured
from unlit.modules.workflow.domain.errors import GitError

STATUS_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(merge_status()),
                        exit_code=128)

MEASURES = [
    pytest.param((in_progress(), {"a.js": MARKED}), MeasureMerge(Path(WT)), MergeMeasured(True, "UU a.js\n", ("a.js",)),
                 id="a merge in progress is measured with its marked file"),
    pytest.param((finished(), {"a.js": PLAIN}), MeasureMerge(Path(WT)), MergeMeasured(False, "", ()),
                 id="a finished merge leaves nothing to report"),
    pytest.param(({**finished(), merge_status(): STATUS_BROKE}, {"a.js": PLAIN}), MeasureMerge(Path(WT)),
                 GitFailed(str(STATUS_BROKE), 128),
                 id="a failing status is a git failure"),
]


@pytest.mark.parametrize("given, when, then", MEASURES)
def test_measure_merge(given, when, then):
    answers, touched = given
    assert step_parts(answers, held(touched)).controller.measure_merge(when) == then


def test_measure_merge_lets_an_unreadable_touched_file_propagate():
    unreadable = Path(WT) / "a.js"
    files = FakeFiles(files={unreadable: MARKED}, refused={unreadable: PermissionError(13, "Permission denied", str(unreadable))})

    with pytest.raises(PermissionError):
        step_parts(in_progress(), files).controller.measure_merge(MeasureMerge(Path(WT)))
```

Why each row's answers are complete (so a `LookupError` from `FakeGitPort` means a real bug, not a missing script):
- `FRESH`: `ensure` runs `REFS`, `LIST`, `PROBE` (exit 1, so the base stays `main`), then under the lock `LIST` and
  `FRESH_ADD`, then `rev_list()`.
- `BEHIND_FRESH` with `fast_forward=True`: the five probes of `BEHIND`, then under the lock `LIST` (main is checked out
  at `REPO`), `checkout_status()` clean, `fast_forward_merge()`; then `PROBE` resolves, so the add cuts from
  `origin/main` and counts against it. Without `fast_forward`, the probes never run and the rest is the same.
- `unregistered()` / `registered()` come from `integrate_answers.py` and are the same scripts
  `test_integrate_service.py` uses.

- [ ] **Step 2: Run the test**

Run: `uv run pytest tests/modules/workflow/application/test_ensure_worktree.py tests/modules/workflow/application/test_merge_tip.py tests/modules/workflow/application/test_measure_merge.py -q`
Expected: PASS (7 + 7 + 3 rows + 1). This task follows Task 3's controller; to see RED first, temporarily change
`ensure_worktree`'s `base_fast_forwarded=report.get("base_fast_forwarded", False)` to `base_fast_forwarded=False`, run,
see `a stale base fast-forwarded on request is reported` fail, and restore it.

- [ ] **Step 3: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, with no `strict:` finding left (the six `test_<use_case>.py` files now exist).

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/test_ensure_worktree.py tests/modules/workflow/application/test_merge_tip.py \
  tests/modules/workflow/application/test_measure_merge.py
git commit -m "test(workflow): ensure_worktree, merge_tip and measure_merge use cases"
```

---

### Task 5: The test map's milestone-5 section, and the card's closing commit

**Files:**
- Modify: `docs/project/engine-test-map/README.md` (insert between the end of `## Milestone 4: left for the composition
  root, milestone 5`, l. 1243-1262, and `## Not yet brought over`, l. 1263)

**Interfaces:**
- Consumes: the use case names of Tasks 2-4.
- Produces: nothing code uses.

- [ ] **Step 1: Insert the section**

Insert, directly before the line `## Not yet brought over`, this block (followed by one blank line):

```markdown
## Milestone 5: use cases added to workflow

`runs` reaches git, worktrees and merges only through `workflow`'s controller. Each git call of `am`'s `bases.py`,
`integration.py`, `runs.py` and `orchestrate.py` and the `workflow` use case that carries it. The behaviors are already
mapped by milestone 4's `worktree`, `integrate` and merge-gate rows, so this list names no test.

- `runs.py:109` `_git_out` (callers `_branch_exists` l. 117, `_branch_candidates` l. 124, `resolve_base_branch` l. 129):
  `rev-parse --verify --quiet refs/heads/<n>` and `refs/remotes/origin/<n>`, `for-each-ref --format=%(refname:short)
  refs/heads`, `symbolic-ref --quiet --short refs/remotes/origin/HEAD`, `symbolic-ref --quiet --short HEAD` →
  `RunGit` (the caller strips and decides what a failure means).
- `orchestrate.py:571` `refresh_git`: under the repository's git lock, `remote`, `fetch origin` only when `origin` is an
  exact entry, `worktree prune` → `RefreshRepository`.
- `orchestrate.py:2884` `_local_branch_exists`: `rev-parse --verify --quiet refs/heads/<branch>`, exit 1 is absent, no
  lock → `CheckRef`.
- `bases.py:105` `_missing_tips` → `steps/integrate.py:205` `_ref_exists`: `rev-parse --verify --quiet <tip>`, exit 1 is
  absent → `CheckRef`.
- `bases.py:115` `_in_progress_tip`: `rev-parse --verify --quiet MERGE_HEAD`, then per tip `rev-parse --verify
  <tip>^{commit}` → `RunGit` (both commands; a failure's exit code is in the result).
- `bases.py:~325` `worktree.ensure(branch, base, worktree, repo_dir)` → `EnsureWorktree` over `WorktreeService.ensure`.
- `bases.py:336`, `integration.py:224` `integrate.merge_tip(...)` → `MergeTip` over `IntegrateService.merge_tip`.
- None of the four files → `MeasureMerge` over `MergeGateService.measure_merge`: kept because the milestone-5 design lists
  "measure a merge" among the `WorkflowSteps` operations.
```

- [ ] **Step 2: Run the gates (the three meta-tests read this file)**

Run: `uv run pytest tests/architecture -q`
Expected: PASS (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py`, `test_no_wall_clock.py`
green: the section has no table and no `Findings` entry).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

Run: `git status --short unlit/modules/runs unlit/bootstrap tests/scenario docs/project/engine-deviations.md`
Expected: no output (none of them changed).

- [ ] **Step 3: Commit, carrying the list in the message**

```bash
git add docs/project/engine-test-map/README.md
git commit -F - <<'EOF'
docs(test-map): milestone 5 use cases added to workflow

The git calls of am's bases.py, integration.py, runs.py and orchestrate.py, and the workflow use case that carries each:

- runs.py:109 _git_out (_branch_exists l. 117, _branch_candidates l. 124, resolve_base_branch l. 129): rev-parse --verify
  --quiet, for-each-ref, symbolic-ref -> RunGit
- orchestrate.py:571 refresh_git: remote, fetch origin when origin is an exact entry, worktree prune, under the git lock
  -> RefreshRepository
- orchestrate.py:2884 _local_branch_exists: rev-parse --verify --quiet refs/heads/<branch> -> CheckRef
- bases.py:105 _missing_tips -> steps/integrate.py:205 _ref_exists: rev-parse --verify --quiet <tip> -> CheckRef
- bases.py:115 _in_progress_tip: rev-parse --verify --quiet MERGE_HEAD, then rev-parse --verify <tip>^{commit} -> RunGit
- bases.py:~325 worktree.ensure -> EnsureWorktree over WorktreeService.ensure
- bases.py:336, integration.py:224 integrate.merge_tip -> MergeTip over IntegrateService.merge_tip
- none of the four files -> MeasureMerge over MergeGateService.measure_merge (the milestone-5 design lists it among the
  WorkflowSteps operations)
EOF
```

---

## Self-review against the spec

- §2 list → Task 5 (README section and commit message), rows 1-8 each present.
- §3.1 shared variants → Task 2 (contract), mapped in Task 3's controller; `OSError` propagation pinned in Task 4.
- §3.2 `run_git` → Task 1 guards, Task 3 service/controller and table (stdout untouched, argv `-C <repo> + argv`,
  exit 1/128/`None`, relative/blank repo, empty argv, no git call).
- §3.3 `check_ref` → Tasks 1 and 3 (exit 0/1/128/`None`, exact argv, blank ref, relative repo).
- §3.4 `refresh_repository` → Tasks 1 and 3 (journal order, exact `origin` match, busy, fetch/remote/prune failing,
  relative repo with empty journal).
- §3.5 `ensure_worktree` → Task 4 (new, existing, fast-forwarded, blank branch, busy, failing add) plus the
  "not asked" row.
- §3.6 `merge_tip` → Task 4 (clean, already merged, conflict, in progress, blank tip, non-conflict failure, busy).
- §3.7 `measure_merge` → Task 4 (in progress, finished, status failing, `OSError`).
- §3.8 constructor and the two test-side constructions → Task 3, Step 5. `unlit/bootstrap/` untouched (checked).
- §4 placement → confirmed with `xarch where` for every new file; correction 1 (service test reaches the controller via
  `helpers.py`) and correction 2 (dict-to-result in the controller) are explained above.
- §5 tests → the logic, contract and six per-use-case integration files (correction 1: the `scenario-coverage` guard fixes
  their names and place); tiers as `xarch where` gives them.
- §6 docs → Task 5; no deviation entry.
- §7 out of scope → Task 5, Step 2's `git status` check.
- Types: names and signatures in Tasks 3-4 match Task 2's contract and Task 1's rules (`required_repo(value, use_case)`,
  `required_argv(argv)`, `required_ref(value)`, `has_origin(remotes)`; `step_parts(answers, files, busy)`).
<!-- task-pipeline: validated -->
