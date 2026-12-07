# 03.5.1.2 runs: repository, branch and run id rules

Card `7cccc24d`, story S1 ("What `runs` stands on") of milestone 5, after card `0e903e5e` (03.5.1.1, the `workflow` use
cases for git). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as
**M5**), and the phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5
(l. 95-120), 6 (l. 121-163) and 7 (l. 164-205). Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin`
(read only).

## 1. Goal

Bring over the part of `am`'s `src/agent_manager/runs.py` that names a run and finds the branch it starts from:

| `am` name (`runs.py` line) | What it does |
|---|---|
| `RUN_ID_TIME_FORMAT` (29) | `"%Y%m%dT%H%M%SZ"` |
| `WORKTREE_PARTS` (32) | `(".claude", "worktrees")` |
| `BaseBranchError` (45) | the refusal of `resolve_base_branch` |
| `_git_out` (109) | `git -C <root> <argv>`, stripped stdout, `None` on any git failure |
| `_branch_exists` (117) | `refs/heads/<n>` or `refs/remotes/origin/<n>` verifies |
| `_branch_candidates` (125) | the local branch names, `[]` when none |
| `resolve_base_branch` (130-164) | the requested branch if it exists, else the derived default, else `BaseBranchError` |
| `mint_run_id` (167) | `<UTC timestamp>-<short card id>` |
| `worktree_for` (177) | `<repo>/.claude/worktrees/<branch segments...>` |

and the port `WorkflowSteps` of `runs` (M5 l. 68-70), which lands here because `resolve_base_branch` is its first user
(M5 l. 79-80). Git is reached only through `workflow`'s `RunGit` use case (M5 l. 210-211, Call 2; the README section
`## Milestone 5: use cases added to workflow`, `docs/project/engine-test-map/README.md` l. 1269-1272).

Write the test maps `docs/project/engine-test-map/test_runs.md` (32 rows) and `test_base_branch.md` (8 rows) (M5 l.
21-23, l. 124-132).

## 2. Inherited constraints

- Placement by the profile, not `am`'s folders; pure rules in `application/logic/` or `domain/`, the world behind a port
  in `application/ports/` with an adapter in `adapters/`, sequences in `application/services/` (M5 l. 56-61, l. 81-84).
- Other modules only through their `contract/`, by an adapter over their controller (M5 l. 62-66; P3 l. 146: git runs
  only through one adapter).
- A port lands in the card whose own code first uses it (M5 l. 79-80); the port holds only what this card's service
  calls.
- Use cases land on the controller with the last card of the story that makes each possible; earlier cards test their
  services directly (M5 l. 195-197). This card adds **no** controller use case and **no** `contract/` name.
- Tests reshaped to `docs/project/testing.md`, each in its folder's tier, no private names, nothing skipped; one map file
  per `am` test file, `Findings` entries each ending with what closes them; no wall clock (M5 l. 124-132; `CLAUDE.md`).
- Texts a person sees keep `am`'s wording; none of the texts here contain `am`, `brd` or `AM_` (P3 §5; M5 l. 95-97).
- No `#` comments in `unlit/` or `tests/`; contract-only docstrings; `tests/scenario/` untouched; never loosen the
  profile, a guard, a gate or a test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 3. Placement (each checked with `uv run xarch where`)

| File | Part, tier of its test |
|---|---|
| `unlit/modules/runs/domain/errors.py` (modify) | domain; unit, `tests/modules/runs/domain/test_errors.py` (modify) |
| `unlit/modules/runs/application/logic/run_id.py` | logic; unit, `tests/modules/runs/application/logic/test_run_id.py` |
| `unlit/modules/runs/application/logic/worktree_path.py` | logic; unit, `tests/modules/runs/application/logic/test_worktree_path.py` |
| `unlit/modules/runs/application/logic/base_branch.py` | logic; unit, `tests/modules/runs/application/logic/test_base_branch.py` |
| `unlit/modules/runs/application/ports/workflow_steps.py` | ports; integration, `tests/modules/runs/application/ports/test_workflow_steps.py` |
| `unlit/modules/runs/application/services/base_branch_service.py` | services; integration, `tests/modules/runs/application/services/test_base_branch_service.py` |
| `unlit/modules/runs/adapters/workflow_module_steps.py` | adapters; unit, `tests/modules/runs/adapters/test_workflow_module_steps.py` |
| `tests/fakes/fake_workflow_steps.py` | fake |

New test folders `tests/modules/runs/application/ports/`, `tests/modules/runs/application/services/` and
`tests/modules/runs/adapters/` each get an empty `__init__.py`.

Logic may not call `Path.resolve`, `Path.absolute`, `Path.cwd`, `datetime.now` (profile `uses.never`); services and
adapters may not call `.resolve()` either. So nothing in this card resolves a path: the caller hands an absolute
repository path, already resolved (the `run` command does that through `runstore`'s `RepoFolders.locate`, cards
`6770729a` / `76c49443`). This is the one shape change from `am`, where `resolve_base_branch` and `worktree_for`
resolved their own argument (section 7, Finding 3).

## 4. Observable behavior

### 4.1 `BaseBranchError` (`runs/domain/errors.py`)

`class BaseBranchError(RuntimeError)`, built as `BaseBranchError(repo: Path, requested: str | None, branches:
Sequence[str])`.

- Attributes: `repo` (the `Path` given), `requested` (as given), `branches` (a `tuple[str, ...]` of the names given, in
  order).
- `listing` is `", ".join(branches)`, or `none` when `branches` is empty.
- `str(error)` when `requested` is not `None`:
  `--base-branch {requested!r} is not a branch of {repo}; existing branches: {listing}`
- `str(error)` when `requested` is `None`:
  ``no --base-branch given and {repo} has no default branch to derive (no origin/HEAD, no commits on the checked-out
  branch, no `master`); pass --base-branch. Existing branches: {listing}`` (one line, the text of `am`'s l. 160-164
  joined).
- `type(error).__name__` is `BaseBranchError` (the envelope's `type` is the class name, a frozen contract, M5 task
  rules). It is a `RuntimeError`, as `am`'s `CliError` base is, and not a `ValueError` (`runs` cannot name `runstore`'s
  `CliError`; Finding 1).

### 4.2 `mint_run_id` (`logic/run_id.py`)

- `RUN_ID_TIME_FORMAT = "%Y%m%dT%H%M%SZ"`.
- `mint_run_id(card_id: str, now: datetime) -> str` returns `f"{now.strftime(RUN_ID_TIME_FORMAT)}-{short_id(card_id)}"`
  with `short_id` from `unlit/kernel/logic/short_id.py`. `now` is used as given (the caller passes UTC; no conversion,
  as `am`).
- A card id that is not 32 hex digits once dashes are dropped raises `ValueError("not a card id: <card_id!r>")` (from
  `short_id`).

### 4.3 `worktree_for` (`logic/worktree_path.py`)

- `WORKTREE_PARTS = (".claude", "worktrees")`.
- `worktree_for(repo_dir: Path, branch: str) -> Path` returns `repo_dir.joinpath(*WORKTREE_PARTS, *branch.split("/"))`:
  `m13/task-x` is two path segments.
- `repo_dir` must be absolute: a relative one raises `ValueError(f"worktree_for needs an absolute repo_dir, got
  {repo_dir!r}")`. `am` resolved it against the current folder; every `am` caller passes an already-resolved root
  (`cli.py:1102`, `bases.py:283-284`, `integration.py:204`, `orchestrate.py:841`; `runs.py:423`'s dry-run caller is card
  `ad21bc77`'s), so no recorded output changes (Finding 3).

### 4.4 The base-branch rules (`logic/base_branch.py`)

Pure functions over git's stdout (a `str`, or `None` when git failed), no I/O:

- `ORIGIN_HEAD = ("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")`
- `CHECKED_OUT = ("symbolic-ref", "--quiet", "--short", "HEAD")`
- `LOCAL_BRANCHES = ("for-each-ref", "--format=%(refname:short)", "refs/heads")`
- `branch_probes(name: str) -> tuple[tuple[str, ...], tuple[str, ...]]`: `(("rev-parse", "--verify", "--quiet",
  f"refs/heads/{name}"), ("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{name}"))`, in that order.
- `derived_names(origin_head: str | None, checked_out: str | None) -> tuple[str, ...]`: in order, `origin_head` stripped
  with its `origin/` prefix removed, `checked_out` stripped, then `"master"`; a `None` or an empty (after stripping)
  value is left out. Duplicates are kept (as `am`).
- `listed_branches(stdout: str | None) -> tuple[str, ...]`: `stdout` stripped and split into lines; `()` when `stdout`
  is `None` or empty after stripping.

### 4.5 The port `WorkflowSteps` (`application/ports/workflow_steps.py`)

```python
class WorkflowSteps(Protocol):
    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None: ...
```

Contract (the docstring): runs `git -C <repo> <argv...>` once, read-only as far as this port knows nothing of what
`argv` does; returns git's whole stdout, untouched, when git exited 0, or `None` when git exited non-zero or could not
start. Raises `ValueError` (its message `workflow`'s refusal text) when `repo` is not absolute or `argv` is empty. Only
`run_git`: the other `WorkflowSteps` operations of M5 l. 68-70 (ensure a worktree, merge a tip, measure a merge, card
status) are added by the cards whose code first calls them.

### 4.6 The adapter `WorkflowModuleSteps` (`adapters/workflow_module_steps.py`)

`WorkflowModuleSteps(workflow: _Workflow)`, where `_Workflow` is a private `Protocol` with only
`run_git(self, cmd: RunGit) -> RunGitResult` (from `unlit.modules.workflow.contract`), the pattern of
`unlit/modules/workflow/adapters/harness_launcher.py`. `run_git(repo, argv)` sends `RunGit(repo, argv)` once and:

| `workflow` answers | `run_git` |
|---|---|
| `GitRan(stdout)` | returns `stdout`, untouched |
| `GitFailed(message, exit_code)` (any exit code, `None` included) | returns `None` |
| `StepRefused(message)` | raises `ValueError(message)` |

Reading every git failure as `None` is `am`'s `_git_out`; card `0e903e5e` chose `RunGit`, not `CheckRef`, for exactly
this reason (README l. 1269-1272).

### 4.7 The service `BaseBranchService` (`application/services/base_branch_service.py`)

`BaseBranchService(steps: WorkflowSteps)`, one method:

`resolve(repo: Path, requested: str | None) -> str` — the base branch a run starts from. Read-only: it issues only the
git commands of section 4.4, nothing else, and creates nothing.

- `repo` not absolute: `ValueError(f"resolve needs an absolute repo, got {repo!r}")`; no git call.
- `requested` given: probe `branch_probes(requested)` in order, stopping at the first that answers a `str`; if one does,
  return `requested` as given. Otherwise run `LOCAL_BRANCHES` and raise `BaseBranchError(repo, requested,
  listed_branches(out))`.
- `requested` `None`: run `ORIGIN_HEAD`, then `CHECKED_OUT` (both always, in that order); then for each name of
  `derived_names(...)` in order, probe it as above and return the first that exists. If none does, run
  `LOCAL_BRANCHES` and raise `BaseBranchError(repo, None, listed_branches(out))`.
- A repository git cannot read (every command fails, exit 128) is read as one with no branches: the refusal lists
  `none` (as `am`; Finding 2).
- An empty `requested` (`""`) is a name like any other: its probes are `refs/heads/` and `refs/remotes/origin/`, which
  git refuses, so it is refused with `--base-branch '' is not a branch of ...`.

The exact order of git calls above is `am`'s (l. 138-158) and is asserted by the integration rows.

## 5. Tests

All tables are Given/When/Then with an `id` per row (`AGENTS.md`, `docs/project/testing.md`). No test reaches a private
name, touches real git, the clock or the file system.

### 5.1 Unit: `tests/modules/runs/domain/test_errors.py` (add)

Why unit: an error's message and fields are a value rule, built and asked directly.

`test_a_base_branch_refusal_names_the_repository_and_the_branches` — table over `(requested, branches) -> (str(error),
error.repo, error.requested, error.branches, type(error).__name__, isinstance(error, RuntimeError))`:

| id | requested | branches | message |
|---|---|---|---|
| `requested-with-branches` | `"master"` | `["develop", "main"]` | `--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main` |
| `requested-no-branches` | `"master"` | `[]` | `... existing branches: none` |
| `derived-with-branches` | `None` | `["develop"]` | the derived text ending `Existing branches: develop` |
| `derived-no-branches` | `None` | `[]` | the derived text ending `Existing branches: none` |

`branches` given as a list comes back a tuple.

### 5.2 Unit: `tests/modules/runs/application/logic/test_run_id.py`

Why unit: a pure rule over a fixed `datetime`.

- `test_run_id_time_format_keeps_its_value`: `RUN_ID_TIME_FORMAT == "%Y%m%dT%H%M%SZ"`.
- `test_mint_run_id_is_the_utc_timestamp_dash_the_short_id`: card `46244d0e-1111-2222-3333-444455556666`, `now =
  datetime(2026, 9, 30, 12, 34, 56, tzinfo=timezone.utc)` → `"20260930T123456Z-46244d0e"`; row `uppercase-id` (the id
  upper-cased gives the same lowercase short id).
- `test_mint_run_id_refuses_what_is_not_a_card_id`: rows `not-a-card` → `ValueError("not a card id: 'not-a-card'")`,
  `empty` → `ValueError("not a card id: ''")`.

### 5.3 Unit: `tests/modules/runs/application/logic/test_worktree_path.py`

Why unit: a pure path join.

- `test_worktree_parts_keep_their_value`.
- `test_worktree_for_splits_the_branch_into_path_segments`: rows `nested` (`/w/repo`, `m13/task-x` →
  `/w/repo/.claude/worktrees/m13/task-x`), `flat` (`main` → `/w/repo/.claude/worktrees/main`), `deep` (`a/b/c` → three
  segments); the answer `is_absolute()`.
- `test_worktree_for_refuses_a_relative_repo_dir`: `Path("repo")` → `ValueError("worktree_for needs an absolute
  repo_dir, got PosixPath('repo')")`.

### 5.4 Unit: `tests/modules/runs/application/logic/test_base_branch.py`

Why unit: pure parsing of git's stdout.

- `test_the_git_commands_keep_their_arguments`: the three constants and `branch_probes("m1/x")`.
- `test_derived_names_take_origin_head_then_the_checked_out_branch_then_master`: rows `both` (`"origin/trunk\n"`,
  `"feature\n"` → `("trunk", "feature", "master")`), `no-origin-head` (`None`, `"main\n"` → `("main", "master")`),
  `detached` (`None`, `None` → `("master",)`), `empty-answers` (`""`, `"  \n"` → `("master",)`), `same-twice`
  (`"origin/main"`, `"main"` → `("main", "main", "master")`), `no-prefix` (`"trunk"`, `None` → `("trunk", "master")`).
- `test_listed_branches_are_the_lines_of_the_answer`: rows `two` (`"develop\nmain\n"` → `("develop", "main")`),
  `none-answered` (`None` → `()`), `empty` (`""` → `()`), `blank` (`"\n"` → `()`), `slashed` (`"m1/task-x\n"` →
  `("m1/task-x",)`).

### 5.5 Unit: `tests/modules/runs/adapters/test_workflow_module_steps.py`

Why unit: an adapter's translation, handed a stub of the controller it wraps (no fakes in this tier).

`test_run_git_translates_each_answer` — a stub `run_git(cmd)` that records `cmd` and returns the row's result:

| id | stub answers | then |
|---|---|---|
| `ran` | `GitRan("main\n")` | returns `"main\n"` |
| `ran-empty` | `GitRan("")` | returns `""` (not `None`) |
| `failed-exit-1` | `GitFailed("no output ...", 1)` | returns `None` |
| `failed-exit-128` | `GitFailed("fatal: not a git repository ...", 128)` | returns `None` |
| `failed-no-git` | `GitFailed("could not run git: ...", None)` | returns `None` |
| `refused` | `StepRefused("run_git needs an absolute path for repo, got PosixPath('rel')")` | raises `ValueError` with that message |

Every row also asserts the stub received exactly `[RunGit(Path("/w/repo"), ("symbolic-ref", "--quiet", "--short",
"HEAD"))]`.

### 5.6 Fake and its conformance: `tests/fakes/fake_workflow_steps.py`, `tests/modules/runs/application/ports/test_workflow_steps.py`

`FakeWorkflowSteps(answers: Mapping[tuple[str, ...], str | None] | None = None)`: answers keyed by `argv`; a `str` or
`None` answer is returned on every call with that `argv`; an unscripted `argv` raises `LookupError(f"no git answer
scripted for {argv!r}")` (a bug of the test, never a git failure); `calls: list[tuple[Path, tuple[str, ...]]]` records
every call in order, an unscripted one included. Docstring states that contract (as `tests/fakes/fake_git.py` does).

Why integration: the profile puts a port's test there; it proves the fake honours the port (shape of
`tests/modules/workflow/application/ports/test_git.py`):

- `test_a_scripted_stdout_is_returned_as_it_is` (typed `port: WorkflowSteps`).
- `test_a_scripted_failure_is_none`.
- `test_every_call_is_recorded_in_order_with_its_repo`.
- `test_an_unscripted_argv_is_a_bug_of_the_test` (exact `LookupError` text; the call is still recorded).

### 5.7 Integration: `tests/modules/runs/application/services/test_base_branch_service.py`

Why integration: the service is a sequence over the `WorkflowSteps` port, driven with `FakeWorkflowSteps`; it is the
use case's only entry until card `76c49443` puts it behind the controller (M5 l. 195-197).

`test_resolve` — `given` the fake's script, `when` `(repo, requested)`, `then` the branch or the
`(type name, message)` of the raised error, and `calls` the exact list of argv (repo `/w/repo` in each). Shared names
for the scripts (`ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`, `heads(n)`, `remote(n)`) come from the logic module
or a local helper in the test file. Rows (the `am` test each reshapes in brackets):

| id | given (answers; omitted means not called) | when | then |
|---|---|---|---|
| `defaults-to-the-checked-out-main` [l. 39] | origin HEAD `None`, HEAD `"main\n"`, `heads(main)` `""` | `None` | `"main"`; calls origin HEAD, HEAD, `heads(main)` |
| `origin-head-wins-over-the-checked-out-branch` [l. 43] | origin HEAD `"origin/trunk\n"`, HEAD `"feature\n"`, `heads(trunk)` `""` | `None` | `"trunk"` |
| `origin-head-on-the-remote-only` (added) | origin HEAD `"origin/trunk\n"`, HEAD `"main\n"`, `heads(trunk)` `None`, `remote(trunk)` `""` | `None` | `"trunk"` |
| `dangling-origin-head-falls-back` [l. 53] | origin HEAD `"origin/gone\n"`, HEAD `"main\n"`, `heads(gone)`/`remote(gone)` `None`, `heads(main)` `""` | `None` | `"main"` |
| `master-checked-out` [l. 60, first half] | origin HEAD `None`, HEAD `"master\n"`, `heads(master)` `""` | `None` | `"master"` |
| `master-when-detached` (added, the rule's own case) | origin HEAD `None`, HEAD `None`, `heads(master)` `""` | `None` | `"master"` |
| `no-default-on-an-unborn-branch` [l. 60, second half] | origin HEAD `None`, HEAD `"main\n"`, all probes of `main` and `master` `None`, local branches `""` | `None` | `BaseBranchError`, derived text, `Existing branches: none` |
| `no-default-lists-the-branches` (added) | origin HEAD `None`, HEAD `None`, probes of `master` `None`, local branches `"develop\nfeature\n"` | `None` | `BaseBranchError`, `... Existing branches: develop, feature` |
| `not-a-git-repository` (added) | every command `None` | `None` | `BaseBranchError`, `... Existing branches: none` |
| `explicit-local-branch-kept` [l. 69] | `heads(develop)` `""` | `"develop"` | `"develop"`; calls only `heads(develop)` (no `symbolic-ref`) |
| `explicit-remote-branch-kept` (added) | `heads(release)` `None`, `remote(release)` `""` | `"release"` | `"release"` |
| `explicit-missing-refused-listing-branches` [l. 76] | probes of `master` `None`, local branches `"develop\nmain\n"` | `"master"` | `BaseBranchError`, `--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main` |
| `explicit-missing-in-a-repository-with-no-branches` (added) | probes of `master` `None`, local branches `""` | `"master"` | `... existing branches: none` |
| `explicit-empty-name-refused` (added) | `heads("")` `None`, `remote("")` `None`, local branches `"main\n"` | `""` | `--base-branch '' is not a branch of /w/repo; existing branches: main` |
| `relative-repo-refused` (added) | none | `(Path("repo"), None)` | `ValueError`, `resolve needs an absolute repo, got PosixPath('repo')`; no call |

A probe that exists is written `""` above for brevity; the rows script what real git prints, `SHA + "\n"` (a 40-hex
sha), since only `None` against a `str` matters to the service.

Every row asserts the full `calls` list, which proves the order of section 4.7 and that nothing but the read-only
commands of section 4.4 ran (`am`'s "leaves nothing" half of l. 99, at service level).

## 6. Test maps and documents

### 6.1 `docs/project/engine-test-map/test_runs.md` (new)

Format of `test_census.md`: `Source:` line (`am` at `74cc2a0`, `tests/test_runs.py`, which tests
`src/agent_manager/runs.py`; card `7cccc24d`), `## Findings`, `## Where each name went`, `## Tests` (`am test | verdict |
unlit test | note`, the `am` test written `name:line`). Abbreviations defined in the text as `` `X` is `path` `` so the
meta-test resolves them. One row for each of the 32 `def test_` of the file (`grep -n '^def test_' tests/test_runs.py`
in the pin), parametrized ones once:

| `am` test (line) | verdict | `unlit` test / note |
|---|---|---|
| `test_run_id_time_format_and_worktree_parts_keep_their_values:22` | reshaped | `test_run_id.py::test_run_id_time_format_keeps_its_value`, `test_worktree_path.py::test_worktree_parts_keep_their_value` |
| `test_repo_dir_error_is_a_cli_error_is_a_runtime_error:27` | reshaped | `tests/modules/runstore/domain/test_errors.py::test_unknown_run_and_repo_dir_messages` row `repo-dir` (a `RuntimeError`); `RepoDirError` is no `CliError` subclass in `unlit` (Finding 1) |
| `test_resolve_repo_dir_returns_the_absolute_directory:32` | reshaped | `tests/modules/runstore/adapters/test_local_repo_folders.py::test_locate_names_the_real_folder_and_whether_it_is_one` rows `relative`, `absolute` (milestone 2, `test_cli.md` Findings 9, 10) |
| `test_resolve_repo_dir_refuses_a_missing_directory:40` | reshaped | same test row `missing`; `test_errors.py::test_unknown_run_and_repo_dir_messages` row `repo-dir` (the exact message) |
| `test_resolve_repo_dir_refuses_a_file:49` | reshaped | same test row `file` |
| `test_mint_run_id_is_utc_timestamp_dash_short_id:56` | moved | `test_run_id.py::test_mint_run_id_is_the_utc_timestamp_dash_the_short_id` |
| `test_mint_run_id_refuses_a_non_uuid_card_id:61` | moved | `test_run_id.py::test_mint_run_id_refuses_what_is_not_a_card_id` |
| `test_worktree_for_splits_the_branch_into_path_segments:67` | reshaped | `test_worktree_path.py::test_worktree_for_splits_the_branch_into_path_segments` (the repo is given absolute; Finding 3) |
| `test_unknown_run_names_the_run_and_the_listing_command:150` | reshaped | `test_errors.py::test_unknown_run_and_repo_dir_messages` row `machine-wide` (`unlit runs --all-projects`; milestone 2) |
| `test_runs_source_imports_neither_typer_nor_cli_nor_launcher:98`, `test_importing_runs_loads_neither_typer_nor_cli:112` | left | held by `xarch check --strict` (`application/` may import no `cli/` and no library; `tests/architecture/test_rules.py` runs it) |
| `test_cli_re_exports_the_moved_name_as_the_same_object:144` | left | no `cli` re-export exists: `cli/` reaches `runs` through its controller and `contract/` (the profile) |
| `test_gate_context_shape:73`, `test_gate_context_coerces_allow_no_verification_to_bool:82`, `test_runner_factory_is_a_keyword_only_protocol:88`, `test_cli_error_subclasses_share_the_moved_base:160`, `test_default_runner_factory_stays_in_cli:168`, `test_resume_error_types_are_defined_in_runs:176`, `test_dry_run_plan_is_a_plain_dataclass_of_levels_then_integrate:229`, every `test_compute_dry_run_plan_*` (240, 304, 319, 331, 346, 353, 364), `test_checkpoint_resume_phase_stays_in_cli:427`, the three `test_with_harness_override_*` (446, 460, 475) | left | `card 03.5.1.3` (one row each) |
| `test_cli_dry_run_payload_delegates_the_plan_to_runs:379`, `test_cli_dry_run_payload_is_the_plan_wrapped_in_the_envelope:408` | left | `card 03.5.7.2` (one row each) |

`## Where each name went`: `RUN_ID_TIME_FORMAT`, `mint_run_id` → `logic/run_id.py`; `WORKTREE_PARTS`, `worktree_for` →
`logic/worktree_path.py`; `BaseBranchError` → `runs/domain/errors.py`; `_git_out` → `WorkflowSteps.run_git` over
`WorkflowModuleSteps` (`RunGit`), stripping in `logic/base_branch.py`; `_branch_exists`, `_branch_candidates`,
`resolve_base_branch` → `BaseBranchService.resolve` with `branch_probes`, `derived_names`, `listed_branches`;
`CliError`, `RepoDirError`, `resolve_repo_dir`, `UnknownRunError`, `unknown_run` → `runstore` (milestone 2); the rest →
card 03.5.1.3.

### 6.2 `docs/project/engine-test-map/test_base_branch.md` (new)

Same format, card `7cccc24d`, 8 rows:

| `am` test (line) | verdict | `unlit` test / note |
|---|---|---|
| `test_a_repository_whose_default_branch_is_main_defaults_to_main:39` | reshaped | `test_base_branch_service.py::test_resolve` row `defaults-to-the-checked-out-main` |
| `test_origin_head_wins_over_the_checked_out_branch:43` | reshaped | row `origin-head-wins-over-the-checked-out-branch` |
| `test_a_dangling_origin_head_falls_back_to_the_checked_out_branch:53` | reshaped | row `dangling-origin-head-falls-back` |
| `test_master_is_used_only_when_it_exists:60` | reshaped | rows `master-checked-out`, `master-when-detached`, `no-default-on-an-unborn-branch` |
| `test_an_explicit_existing_branch_is_kept:69` | reshaped | row `explicit-local-branch-kept` |
| `test_an_explicit_missing_branch_is_refused_listing_the_candidates:76` | reshaped | row `explicit-missing-refused-listing-branches`; message also by `tests/modules/runs/domain/test_errors.py::test_a_base_branch_refusal_names_the_repository_and_the_branches` |
| `test_a_missing_base_branch_is_refused_in_preflight_and_leaves_nothing:100` | left | `card 03.5.8.5`: the envelope (type `BaseBranchError`, exit 1) and the empty data folder need the `run` command; the read-only half is `test_resolve`'s `calls` column (Finding 4) |
| `test_a_milestone_dry_run_without_base_branch_plans_against_the_default:120` | left | `card 03.5.7.2`: needs the dry run (Finding 5) |

`## Added`: the `(added)` rows of section 5.7 and the logic, adapter and fake tests of 5.2-5.6.

### 6.3 Findings (every entry ends with a closing the meta-test accepts)

In `test_runs.md`:

1. `BaseBranchError` and `runstore`'s `RepoDirError` are `RuntimeError`s, not subclasses of a shared `CliError`
   (`runs` may not import `runstore`'s domain; `RepoDirError` already was not one). The envelope keys on the class
   name, so what a person sees does not change; how `runs`' refusals reach the envelope is the `run` command's.
   Closed by card `76c49443`.
2. A folder git cannot read is read as a repository with no branches, so its refusal says `not a branch of <repo>;
   existing branches: none` (as `am`, whose `_git_out` swallowed every `GitError`; `test_resolve` row
   `not-a-git-repository`). None, by design.
3. `worktree_for` and `BaseBranchService.resolve` take an absolute path and refuse a relative one, where `am` resolved
   theirs against the current folder; the profile bans `.resolve()` there, and every `am` caller passes a resolved
   root. The `run` command resolves `--repo-dir` first (through `RepoFolders.locate`), so a missing `--repo-dir` is
   refused as `RepoDirError` before `BaseBranchError`, as in `am`. Closed by card `6770729a`.

In `test_base_branch.md`:

4. The refusal of a missing `--base-branch` as an `ok: false` envelope of type `BaseBranchError` with exit 1, before any
   run folder, journal line, branch or worktree exists, for the eight run kinds of `am`'s `REFUSED_RUNS`. Closed by card
   `76c49443`.
5. A milestone dry run without `--base-branch` plans against the derived default (`"base": "main"`). Closed by card
   `f809f3cb`.
6. Every base-branch row scripts git's answers through `FakeWorkflowSteps`; that real git answers those four commands
   as scripted (exit 1 for a missing ref, `origin/<name>` from `symbolic-ref --short`) is proved by `workflow`'s
   `GitCli` and `RunGit` tests and by the replay. Milestone 5 (the replay, story S9).

### 6.4 Other documents

- `docs/project/engine-test-map/test_cli.md`: the three rows `test_mint_run_id_is_the_timestamp_and_the_cards_short_id:113`,
  `test_mint_run_id_refuses_something_that_is_not_a_card_id:121`, `test_worktree_for_is_absolute_and_under_dot_claude_worktrees:126`
  change from `left` to `reshaped`, naming the tests of 5.2 and 5.3 by full path (add card `7cccc24d` to its `Source:`
  line).
- `docs/project/engine-test-map/README.md`:
  - a new section `## Milestone 5: the files mapped`, placed just before `## Milestone 5: use cases added to workflow`,
    holding the table of the milestone-1 section's shape (`Map | am test file | Card | Tests | Mapped | Left | Added`)
    with the two rows `test_runs.md` (32 tests; mapped and left counted from the file as written) and
    `test_base_branch.md` (8, 6, 2), and one sentence that each later milestone-5 card adds or updates its row;
  - `## Not yet brought over`, the source row `5, runs`: `runs.py` becomes "`runs.py`'s `RunnerFactory`,
    `with_harness_override`, `gate_context`, the resume selection and the dry-run plan (l. 187-431)"; the test-file row
    `5`: drop `tests/test_base_branch.py`, and write `tests/test_runs.py` as "(its card 03.5.1.3 and 03.5.7.2 rows)".
- No section in `docs/project/engine-deviations.md`: nothing here changes what `am` printed or did for any input a
  caller of `am` gave (Finding 3 is a shape change at an internal seam, not a deviation).

## 7. Out of scope

- `RunnerFactory`, `with_harness_override`, `gate_context`, `select_resumable`, `orphan_attempts`,
  `continuable_checkpoint`, `DryRunPlan`, `compute_dry_run_plan`, `NotResumableError`, `CheckpointMismatchError`: card
  `ad21bc77` (03.5.1.3).
- `RunSettings` and the profile's `run.base_branch`: card `579575a7` (03.5.1.4).
- Any controller use case, `contract/` name, `cli/` command or composition-root wiring of `BaseBranchService` /
  `WorkflowModuleSteps`: story S8 (`6770729a`, `76c49443`, `67fd98f3`).
- The preflights that call `resolve_base_branch` (S4: `977475a8`, `8d0b27ae`, `321468e4`), the dry run (`f809f3cb`),
  merged bases' use of `worktree_for` and their own git probes needing exit codes (`b97774ca`, which extends
  `WorkflowSteps` with what it needs).
- Other `WorkflowSteps` operations (ensure, merge, measure, card status).
- `resolve_repo_dir`, `RepoDirError`, `UnknownRunError`, `CliError`: already in `runstore` (milestone 2); only mapped.
- Anything under `tests/scenario/`.

## 8. Tasks for the planner

Each task ends with the three gates green; the plan uses the writing-plans format (header, Global Constraints, Review
Focus, tasks with Files / Interfaces / TDD steps). A suggested cut:

1. **Pure rules and the error.** `BaseBranchError` (4.1) and tests 5.1; `run_id.py` (4.2) and 5.2;
   `worktree_path.py` (4.3) and 5.3; `base_branch.py` (4.4) and 5.4. Produces the names later tasks import:
   `BaseBranchError(repo, requested, branches)`, `mint_run_id`, `RUN_ID_TIME_FORMAT`, `worktree_for`, `WORKTREE_PARTS`,
   `ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`, `branch_probes`, `derived_names`, `listed_branches`.
2. **Port, fake, service.** `WorkflowSteps` (4.5), `FakeWorkflowSteps` and 5.6, `BaseBranchService` (4.7) and 5.7, in
   one task: the dead-code guard refuses the port without its service user, and the fake without a test using it.
3. **Adapter.** `WorkflowModuleSteps` (4.6) and 5.5.
4. **Maps and README** (section 6), checked by `tests/architecture/test_map_rows_name_real_tests.py` and
   `test_findings_name_their_closing.py`.

Review Focus candidates for the plan (inputs the spec implies that a person would hit): a `symbolic-ref` answer with
surrounding whitespace or no trailing newline; an `origin/HEAD` that points at a branch existing only on the remote; a
requested branch that exists only as `origin/<name>`; a requested name containing `/` (`release/1.2`: the probes are
`refs/heads/release/1.2` and `refs/remotes/origin/release/1.2`); a folder that is not a git repository.

## 9. Amendment at planning: the adapter waits for the cycle to be cut

The plan critic applied the first plan to the worktree: every test and `ruff` passed, but `uv run xarch check --strict`
(and `tests/architecture/test_rules.py::test_the_architecture_holds`) failed its `cycles` rule once
`unlit/modules/runs/adapters/workflow_module_steps.py` existed. Its import of `unlit.modules.workflow.contract` adds the
edge `runs → workflow`, which closes the existing path `workflow → runstore` (`workflow/adapters/runstore_journal.py`)
and `runstore → runs` (six `runstore/adapters/` files import the run records `Attempt`, `PhaseRun`, `Run`, `RunConfig`,
`StoryRun`, `SubtaskRun` from `unlit.modules.runs.contract`). Without the adapter's files the gate is `OK: no
violations`.

`CLAUDE.md` forbids loosening the profile or a guard, and which edge to cut (P3 §6 draws no `runstore → runs` arrow and
puts "the run and card records of models that more than one module names" in `kernel/`, but moving them is a refactor of
`runstore` and `runs` far outside this card) is the maintainer's decision, not this card's. So:

- **Withdrawn from this card:** section 4.6 (`WorkflowModuleSteps`), section 5.5 (its test), the placement rows of
  `unlit/modules/runs/adapters/workflow_module_steps.py` and `tests/modules/runs/adapters/test_workflow_module_steps.py`,
  the folder `tests/modules/runs/adapters/`, and task 3 of section 8.
- **Kept:** the port `WorkflowSteps` (4.5) with its fake and conformance test (5.6), and `BaseBranchService` (4.7,
  5.7), which reach git only through that port. Nothing in this card calls `workflow`.
- **Recorded:** `test_runs.md` gains Finding 4: the adapter `WorkflowModuleSteps` (`WorkflowSteps` over `workflow`'s
  `RunGit`, the translation of section 4.6) is not built until the cycle `runs → workflow → runstore → runs` is cut;
  it ends `Milestone 5, the maintainer's call.` `## Where each name went` names `_git_out` → `WorkflowSteps.run_git`
  (the adapter: Finding 4). `test_base_branch.md`'s `## Added` drops the adapter row (16 added, not 17).
- The same cycle blocks every later card that puts a `runs` adapter over `workflow`'s controller (`SubtaskWalker`, the
  ensure, merge and measure steps), so the decision is needed before those cards.

---

# 03.5.1.2 runs: repository, branch and run id rules — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s run id, worktree path and base-branch rules into `runs` (logic, a domain error, the port
`WorkflowSteps` with its fake, the service `BaseBranchService`), and write the test maps `test_runs.md` and
`test_base_branch.md`. The adapter `WorkflowModuleSteps` is withdrawn from this card (spec §9).

**Architecture:** Pure rules go in `unlit/modules/runs/application/logic/` (`run_id.py`, `worktree_path.py`,
`base_branch.py`), the refusal in `unlit/modules/runs/domain/errors.py`. `BaseBranchService.resolve` is the only code
that runs git, through the read port `WorkflowSteps.run_git(repo, argv) -> str | None`, which `FakeWorkflowSteps`
implements for the tests. No file in this card imports another module (`unlit.modules.workflow` included): a `runs`
adapter over `workflow`'s contract closes the import cycle `runs → workflow → runstore → runs` that
`xarch check --strict` refuses (spec §9). No adapter, no controller use case, no `contract/` name, no wiring.

**Tech Stack:** Python 3.13, stdlib only (`pathlib`, `datetime`, `typing.Protocol`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-5-1-2-runs-7cccc24d.md` (prepended above, verbatim).

## Global Constraints

- Gates, all green after every task: `timeout 900 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only: never history, implementation, or a comparison with `am`; never name `am`.
- Texts a person sees keep `am`'s wording; none contains `am`, `brd` or `AM_`.
- `tests/scenario/` is never edited. The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` is read only.
- No controller use case, no `contract/` name, no `cli/` command, no `bootstrap/` wiring in this card.
- Logic may not call `Path.resolve`, `Path.absolute`, `Path.cwd`, `datetime.now`; services and adapters may not call
  `.resolve()`. Nothing in this card resolves a path: a relative path is refused with `ValueError`.
- No test touches real git, the clock or the file system; no test asserts on the wall clock.
- Never loosen the profile, a guard, a gate or an existing test; never skip a test.
- Line length 140 (`ruff.toml`). Import order is `ruff`'s rule `I`: after adding imports, run `uv run ruff check --fix`
  and keep its order. `pytest.mark.parametrize` names are one comma-separated string; rows are a list of
  `pytest.param(...)`, each with an `id`. `pytest.raises(ValueError)` needs `match=` (ruff `PT011`).
- A table test's body has no `if`, `match`, `try`, `for` or `while` (`docs/project/testing.md` §5.2); a row whose
  answer is a raised error goes through a module-level helper that catches it (the pattern of `ensured(...)` in
  `tests/modules/workflow/application/services/test_worktree_service.py`).
- A test file imports no other test file; only `tests/fakes/` is shared.
- `docs/project/engine-deviations.md`: no entry (spec §6.4).
- Never run a bare `kill`/`pkill`; stop a stuck test with `timeout`.

## Choices made while planning

1. **The service has no private helpers.** `resolve` folds both branches into one loop over the names to probe
   (`(requested,)`, or `derived_names(...)`), so no one-statement private method exists for the `pass-through` guard
   (`guards.pass-through: {parts: [services, controller, adapters]}`) to read. The git calls and their order are
   exactly spec §4.7.
2. **Table tests whose rows may raise use a helper.** `resolved(given, when)` in the service test catches the error
   and returns `(type name, message)`, so the table body stays one `assert`.
3. **Map Findings are numbered per map.** Spec §6.3 numbers the findings 1-6 across both maps; in the files,
   `test_runs.md` holds 1-3 plus spec §9's Finding 4, and `test_base_branch.md` holds its own 1-3 (spec's 4, 5, 6). The rows of
   `test_base_branch.md` cite "Finding 1" / "Finding 2" accordingly.
4. **`## Added` of `test_base_branch.md` is a table** with an `` `unlit` test `` column, so
   `tests/architecture/test_map_rows_name_real_tests.py` checks each reference; `test_runs.md`'s one added test is an
   `added` row of its `## Tests` table, as `test_census.md` does.
5. **`test_cli.md`'s counts in the README change**: its three rows move from `left` to `reshaped`, so the milestone-2
   table's `test_cli.md` row goes from `231 | 417` to `234 | 414`, and that table's total from `872 | 531` to
   `875 | 528`.
6. **One added service row**, `explicit-slashed-branch-kept`, and three added logic rows (`padded`, `origin-only`,
   `no-trailing-newline`) pin the Review Focus below.
7. **The adapter is withdrawn (spec §9).** The first plan's Task 3 (`WorkflowModuleSteps`) failed
   `xarch check --strict`'s `cycles` rule: `runs → workflow` (its import of `unlit.modules.workflow.contract`) closes
   `workflow → runstore` (`workflow/adapters/runstore_journal.py`) and `runstore → runs` (six `runstore/adapters/`
   files import `runs.contract`'s run records). Cutting one of those edges is the maintainer's call, not this card's,
   and the profile and guards are never loosened, so this card builds no adapter and creates no
   `unlit/modules/runs/adapters/` file and no `tests/modules/runs/adapters/` folder. `test_runs.md` records it as
   Finding 4, closed by "Milestone 5, the maintainer's call". Tasks 1 and 2 and the maps were verified green by the
   critic without the adapter.

## Review Focus

1. A requested name holding `/` (`release/1.2`) that exists only as `origin/release/1.2`: expect `"release/1.2"`, after
   probing `refs/heads/release/1.2` then `refs/remotes/origin/release/1.2`. Pinned in Task 2
   (`id="explicit-slashed-branch-kept"`).
2. A `symbolic-ref` answer with surrounding whitespace (`"  origin/trunk \n"`, `" feature\t\n"`) or with no trailing
   newline (`"trunk"`): expect the stripped names `("trunk", "feature", "master")` / `("trunk", "master")`. Pinned in
   Task 1 (`id="padded"`, `id="no-prefix"`), and a `for-each-ref` answer with no trailing newline (`id="no-trailing-newline"`).
3. An `origin/HEAD` that points at a branch existing only on the remote: expect that branch, not the checked-out one.
   Pinned in Task 2 (`id="origin-head-on-the-remote-only"`).
4. A requested branch that exists only as `origin/<name>`: expect it kept as typed. Pinned in Task 2
   (`id="explicit-remote-branch-kept"`).
5. A folder that is not a git repository (every git command fails): expect `BaseBranchError` ending
   `Existing branches: none`, never a crash or a `LookupError`. Pinned in Task 2 (`id="not-a-git-repository"`); and an
   `origin/HEAD` of just `origin/` reads as no name (Task 1, `id="origin-only"`).

## File map

| File | Status | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/errors.py` | modify | `BaseBranchError` |
| `tests/modules/runs/domain/test_errors.py` | modify | its message and fields |
| `unlit/modules/runs/application/logic/run_id.py` | create | `RUN_ID_TIME_FORMAT`, `mint_run_id` |
| `tests/modules/runs/application/logic/test_run_id.py` | create | unit tests |
| `unlit/modules/runs/application/logic/worktree_path.py` | create | `WORKTREE_PARTS`, `worktree_for` |
| `tests/modules/runs/application/logic/test_worktree_path.py` | create | unit tests |
| `unlit/modules/runs/application/logic/base_branch.py` | create | `ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`, `branch_probes`, `derived_names`, `listed_branches` |
| `tests/modules/runs/application/logic/test_base_branch.py` | create | unit tests |
| `unlit/modules/runs/application/ports/workflow_steps.py` | create | `WorkflowSteps` Protocol |
| `tests/fakes/fake_workflow_steps.py` | create | `FakeWorkflowSteps` |
| `tests/modules/runs/application/ports/__init__.py` | create | empty |
| `tests/modules/runs/application/ports/test_workflow_steps.py` | create | the fake honours the port |
| `unlit/modules/runs/application/services/base_branch_service.py` | create | `BaseBranchService.resolve` |
| `tests/modules/runs/application/services/__init__.py` | create | empty |
| `tests/modules/runs/application/services/test_base_branch_service.py` | create | `test_resolve` table |
| `docs/project/engine-test-map/test_runs.md` | create | map of `am`'s `tests/test_runs.py` |
| `docs/project/engine-test-map/test_base_branch.md` | create | map of `am`'s `tests/test_base_branch.py` |
| `docs/project/engine-test-map/test_cli.md` | modify | three rows `left` → `reshaped`; card in `Source:` |
| `docs/project/engine-test-map/README.md` | modify | `## Milestone 5: the files mapped`; `test_cli.md` counts; `## Not yet brought over` |

---

### Task 1: Pure rules and the error

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (add a class at the end, and imports at the top)
- Modify: `tests/modules/runs/domain/test_errors.py` (add a test at the end, extend the imports)
- Create: `unlit/modules/runs/application/logic/run_id.py`
- Create: `tests/modules/runs/application/logic/test_run_id.py`
- Create: `unlit/modules/runs/application/logic/worktree_path.py`
- Create: `tests/modules/runs/application/logic/test_worktree_path.py`
- Create: `unlit/modules/runs/application/logic/base_branch.py`
- Create: `tests/modules/runs/application/logic/test_base_branch.py`

**Interfaces:**
- Consumes: `short_id(card_id: object) -> str` from `unlit/kernel/logic/short_id.py` (raises
  `ValueError(f"not a card id: {card_id!r}")`).
- Produces (Tasks 2-3 rely on these exact names):
  - `unlit.modules.runs.domain.errors.BaseBranchError(repo: Path, requested: str | None, branches: Sequence[str])`,
    a `RuntimeError` with attributes `repo`, `requested`, `branches: tuple[str, ...]`
  - `unlit.modules.runs.application.logic.run_id`: `RUN_ID_TIME_FORMAT: str`, `mint_run_id(card_id: str, now: datetime) -> str`
  - `unlit.modules.runs.application.logic.worktree_path`: `WORKTREE_PARTS: tuple[str, str]`,
    `worktree_for(repo_dir: Path, branch: str) -> Path`
  - `unlit.modules.runs.application.logic.base_branch`: `ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`
    (each `tuple[str, ...]`), `branch_probes(name: str) -> tuple[tuple[str, ...], tuple[str, ...]]`,
    `derived_names(origin_head: str | None, checked_out: str | None) -> tuple[str, ...]`,
    `listed_branches(stdout: str | None) -> tuple[str, ...]`

- [ ] **Step 1: Write the failing test for `BaseBranchError`**

In `tests/modules/runs/domain/test_errors.py`, add at the top (beside `import pytest`):

```python
from pathlib import Path
```

and extend the import from `unlit.modules.runs.domain.errors` so it reads:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
)
```

Append at the end of the file:

```python
NO_DEFAULT = (
    "no --base-branch given and /w/repo has no default branch to derive (no origin/HEAD, no commits on the checked-out"
    " branch, no `master`); pass --base-branch. Existing branches: "
)


@pytest.mark.parametrize("requested, branches, message", [
    pytest.param("master", ["develop", "main"],
                 "--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main",
                 id="requested-with-branches"),
    pytest.param("master", [], "--base-branch 'master' is not a branch of /w/repo; existing branches: none",
                 id="requested-no-branches"),
    pytest.param(None, ["develop"], NO_DEFAULT + "develop", id="derived-with-branches"),
    pytest.param(None, [], NO_DEFAULT + "none", id="derived-no-branches"),
])
def test_a_base_branch_refusal_names_the_repository_and_the_branches(requested, branches, message):
    error = BaseBranchError(Path("/w/repo"), requested, branches)
    assert (
        str(error), error.repo, error.requested, error.branches, type(error).__name__,
        isinstance(error, RuntimeError), isinstance(error, ValueError),
    ) == (message, Path("/w/repo"), requested, tuple(branches), "BaseBranchError", True, False)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: FAIL (collection error) with `ImportError: cannot import name 'BaseBranchError'`.

- [ ] **Step 3: Implement `BaseBranchError`**

In `unlit/modules/runs/domain/errors.py`, the imports at the top become:

```python
from collections.abc import Sequence
from pathlib import Path
```

Append at the end of the file:

```python
class BaseBranchError(RuntimeError):
    """The branch a run would start from is not a branch of the repository, or no default branch could be derived.

    `repo` is the repository as given, `requested` the branch asked for (`None` when none was), `branches` the
    repository's local branch names as given, in order. The message lists them joined by `, `, or `none` when there
    are none.
    """

    def __init__(self, repo: Path, requested: str | None, branches: Sequence[str]) -> None:
        self.repo = repo
        self.requested = requested
        self.branches = tuple(branches)
        listing = ", ".join(self.branches) if self.branches else "none"
        if requested is None:
            message = (
                f"no --base-branch given and {repo} has no default branch to derive (no origin/HEAD, no commits on the"
                f" checked-out branch, no `master`); pass --base-branch. Existing branches: {listing}"
            )
        else:
            message = f"--base-branch {requested!r} is not a branch of {repo}; existing branches: {listing}"
        super().__init__(message)
```

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: PASS (all tests of the file, the 4 new rows included).

- [ ] **Step 5: Write the failing tests for `mint_run_id`**

Create `tests/modules/runs/application/logic/test_run_id.py`:

```python
import re
from datetime import datetime, timezone

import pytest

from unlit.modules.runs.application.logic.run_id import RUN_ID_TIME_FORMAT, mint_run_id

NOW = datetime(2026, 9, 30, 12, 34, 56, tzinfo=timezone.utc)


def test_run_id_time_format_keeps_its_value():
    assert RUN_ID_TIME_FORMAT == "%Y%m%dT%H%M%SZ"


@pytest.mark.parametrize("card_id, run_id", [
    pytest.param("46244d0e-1111-2222-3333-444455556666", "20260930T123456Z-46244d0e", id="lowercase-id"),
    pytest.param("46244D0E-1111-2222-3333-444455556666", "20260930T123456Z-46244d0e", id="uppercase-id"),
])
def test_mint_run_id_is_the_utc_timestamp_dash_the_short_id(card_id, run_id):
    assert mint_run_id(card_id, NOW) == run_id


@pytest.mark.parametrize("card_id, message", [
    pytest.param("not-a-card", "not a card id: 'not-a-card'", id="not-a-card"),
    pytest.param("", "not a card id: ''", id="empty"),
])
def test_mint_run_id_refuses_what_is_not_a_card_id(card_id, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        mint_run_id(card_id, NOW)
    assert str(raised.value) == message
```

- [ ] **Step 6: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_run_id.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.run_id'`.

- [ ] **Step 7: Implement `run_id.py`**

Create `unlit/modules/runs/application/logic/run_id.py`:

```python
from datetime import datetime

from unlit.kernel.logic.short_id import short_id

RUN_ID_TIME_FORMAT = "%Y%m%dT%H%M%SZ"
"""Sortable, path-safe, second-resolution UTC: the time part of a run id."""


def mint_run_id(card_id: str, now: datetime) -> str:
    """`<now as RUN_ID_TIME_FORMAT>-<short card id>`, `now` used as given.

    A `card_id` that is not 32 hex digits once its dashes are dropped raises `ValueError("not a card id: ...")`.
    """
    return f"{now.strftime(RUN_ID_TIME_FORMAT)}-{short_id(card_id)}"
```

- [ ] **Step 8: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_run_id.py -q`
Expected: PASS (5 tests).

- [ ] **Step 9: Write the failing tests for `worktree_for`**

Create `tests/modules/runs/application/logic/test_worktree_path.py`:

```python
import re
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.worktree_path import WORKTREE_PARTS, worktree_for


def test_worktree_parts_keep_their_value():
    assert WORKTREE_PARTS == (".claude", "worktrees")


@pytest.mark.parametrize("repo_dir, branch, worktree", [
    pytest.param(Path("/w/repo"), "m13/task-x", Path("/w/repo/.claude/worktrees/m13/task-x"), id="nested"),
    pytest.param(Path("/w/repo"), "main", Path("/w/repo/.claude/worktrees/main"), id="flat"),
    pytest.param(Path("/w/repo"), "a/b/c", Path("/w/repo/.claude/worktrees/a/b/c"), id="deep"),
])
def test_worktree_for_splits_the_branch_into_path_segments(repo_dir, branch, worktree):
    answer = worktree_for(repo_dir, branch)
    assert (answer, answer.parts[-len(branch.split("/")):], answer.is_absolute()) == (
        worktree, tuple(branch.split("/")), True)


def test_worktree_for_refuses_a_relative_repo_dir():
    message = "worktree_for needs an absolute repo_dir, got PosixPath('repo')"
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        worktree_for(Path("repo"), "main")
    assert str(raised.value) == message
```

- [ ] **Step 10: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_worktree_path.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.worktree_path'`.

- [ ] **Step 11: Implement `worktree_path.py`**

Create `unlit/modules/runs/application/logic/worktree_path.py`:

```python
from pathlib import Path

WORKTREE_PARTS = (".claude", "worktrees")
"""The folders, under the repository, that hold a run's worktrees."""


def worktree_for(repo_dir: Path, branch: str) -> Path:
    """`<repo_dir>/.claude/worktrees/<branch>`, each `/`-separated segment of `branch` one path segment.

    `repo_dir` must be absolute; a relative one raises `ValueError`, and the answer is then always absolute.
    """
    if not repo_dir.is_absolute():
        raise ValueError(f"worktree_for needs an absolute repo_dir, got {repo_dir!r}")
    return repo_dir.joinpath(*WORKTREE_PARTS, *branch.split("/"))
```

- [ ] **Step 12: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_worktree_path.py -q`
Expected: PASS (5 tests).

- [ ] **Step 13: Write the failing tests for the base-branch rules**

Create `tests/modules/runs/application/logic/test_base_branch.py`:

```python
import pytest

from unlit.modules.runs.application.logic.base_branch import (
    CHECKED_OUT,
    LOCAL_BRANCHES,
    ORIGIN_HEAD,
    branch_probes,
    derived_names,
    listed_branches,
)


def test_the_git_commands_keep_their_arguments():
    assert (ORIGIN_HEAD, CHECKED_OUT, LOCAL_BRANCHES, branch_probes("m1/x")) == (
        ("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"),
        ("symbolic-ref", "--quiet", "--short", "HEAD"),
        ("for-each-ref", "--format=%(refname:short)", "refs/heads"),
        (
            ("rev-parse", "--verify", "--quiet", "refs/heads/m1/x"),
            ("rev-parse", "--verify", "--quiet", "refs/remotes/origin/m1/x"),
        ),
    )


@pytest.mark.parametrize("origin_head, checked_out, names", [
    pytest.param("origin/trunk\n", "feature\n", ("trunk", "feature", "master"), id="both"),
    pytest.param(None, "main\n", ("main", "master"), id="no-origin-head"),
    pytest.param(None, None, ("master",), id="detached"),
    pytest.param("", "  \n", ("master",), id="empty-answers"),
    pytest.param("origin/main", "main", ("main", "main", "master"), id="same-twice"),
    pytest.param("trunk", None, ("trunk", "master"), id="no-prefix"),
    pytest.param("  origin/trunk \n", " feature\t\n", ("trunk", "feature", "master"), id="padded"),
    pytest.param("origin/\n", None, ("master",), id="origin-only"),
])
def test_derived_names_take_origin_head_then_the_checked_out_branch_then_master(origin_head, checked_out, names):
    assert derived_names(origin_head, checked_out) == names


@pytest.mark.parametrize("stdout, branches", [
    pytest.param("develop\nmain\n", ("develop", "main"), id="two"),
    pytest.param(None, (), id="none-answered"),
    pytest.param("", (), id="empty"),
    pytest.param("\n", (), id="blank"),
    pytest.param("m1/task-x\n", ("m1/task-x",), id="slashed"),
    pytest.param("main", ("main",), id="no-trailing-newline"),
])
def test_listed_branches_are_the_lines_of_the_answer(stdout, branches):
    assert listed_branches(stdout) == branches
```

- [ ] **Step 14: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_base_branch.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.base_branch'`.

- [ ] **Step 15: Implement `base_branch.py`**

Create `unlit/modules/runs/application/logic/base_branch.py`:

```python
ORIGIN_HEAD = ("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
"""The git arguments that print the branch `origin/HEAD` points at."""

CHECKED_OUT = ("symbolic-ref", "--quiet", "--short", "HEAD")
"""The git arguments that print the checked-out branch."""

LOCAL_BRANCHES = ("for-each-ref", "--format=%(refname:short)", "refs/heads")
"""The git arguments that list the local branches, one per line."""


def branch_probes(name: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The git arguments that verify `refs/heads/<name>`, then `refs/remotes/origin/<name>`, in that order."""
    return (
        ("rev-parse", "--verify", "--quiet", f"refs/heads/{name}"),
        ("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{name}"),
    )


def derived_names(origin_head: str | None, checked_out: str | None) -> tuple[str, ...]:
    """The default branch names to try, in order: `origin_head` stripped and less its `origin/` prefix, `checked_out`
    stripped, then `master`. A `None` answer, or one empty once stripped, is left out; duplicates are kept."""
    names = (
        origin_head.strip().removeprefix("origin/") if origin_head is not None else "",
        checked_out.strip() if checked_out is not None else "",
        "master",
    )
    return tuple(name for name in names if name)


def listed_branches(stdout: str | None) -> tuple[str, ...]:
    """The lines of `stdout` once stripped; `()` when `stdout` is `None` or empty once stripped."""
    if stdout is None:
        return ()
    return tuple(stdout.strip().splitlines())
```

- [ ] **Step 16: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_base_branch.py -q`
Expected: PASS (15 tests).

- [ ] **Step 17: Run the gates**

Run: `uv run ruff check --fix && uv run ruff check && uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: ruff `All checks passed!`; `xarch check --strict` exits 0 with no violation; pytest all passed.
If `xarch check --strict` reports a violation, fix the code by its `fix:` line (never the profile).

- [ ] **Step 18: Commit**

```bash
git add unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py \
  unlit/modules/runs/application/logic/run_id.py tests/modules/runs/application/logic/test_run_id.py \
  unlit/modules/runs/application/logic/worktree_path.py tests/modules/runs/application/logic/test_worktree_path.py \
  unlit/modules/runs/application/logic/base_branch.py tests/modules/runs/application/logic/test_base_branch.py
git commit -m "feat(runs): run id, worktree path and base-branch rules, BaseBranchError"
```

---

### Task 2: The port `WorkflowSteps`, its fake, and `BaseBranchService`

The port, its fake and its one user land together: `xarch`'s `stand-ins` guard needs `FakeWorkflowSteps` beside the
read port, and `dead-code` needs both reached by a test.

**Files:**
- Create: `unlit/modules/runs/application/ports/workflow_steps.py`
- Create: `tests/fakes/fake_workflow_steps.py`
- Create: `tests/modules/runs/application/ports/__init__.py` (empty)
- Create: `tests/modules/runs/application/ports/test_workflow_steps.py`
- Create: `unlit/modules/runs/application/services/base_branch_service.py`
- Create: `tests/modules/runs/application/services/__init__.py` (empty)
- Create: `tests/modules/runs/application/services/test_base_branch_service.py`

**Interfaces:**
- Consumes (Task 1): `BaseBranchError(repo, requested, branches)`; `ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`,
  `branch_probes(name)`, `derived_names(origin_head, checked_out)`, `listed_branches(stdout)`.
- Produces:
  - `unlit.modules.runs.application.ports.workflow_steps.WorkflowSteps` (Protocol):
    `run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None` (only `FakeWorkflowSteps` implements it in this
    card; the adapter waits for the cycle cut, spec §9)
  - `tests.fakes.fake_workflow_steps.FakeWorkflowSteps(answers: Mapping[tuple[str, ...], str | None] | None = None)`,
    attribute `calls: list[tuple[Path, tuple[str, ...]]]`
  - `unlit.modules.runs.application.services.base_branch_service.BaseBranchService(steps: WorkflowSteps)` with
    `resolve(self, repo: Path, requested: str | None) -> str`

- [ ] **Step 1: Write the port's conformance tests (failing)**

Create `tests/modules/runs/application/ports/__init__.py` empty (zero bytes).

Create `tests/modules/runs/application/ports/test_workflow_steps.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps

REPO = Path("/w/repo")
OTHER = Path("/w/other")
HEAD = ("symbolic-ref", "--quiet", "--short", "HEAD")
LIST = ("for-each-ref", "--format=%(refname:short)", "refs/heads")


def test_a_scripted_stdout_is_returned_as_it_is():
    port: WorkflowSteps = FakeWorkflowSteps({HEAD: "main\n"})

    assert (port.run_git(REPO, HEAD), port.run_git(REPO, HEAD)) == ("main\n", "main\n")


def test_a_scripted_failure_is_none():
    port: WorkflowSteps = FakeWorkflowSteps({HEAD: None})

    assert port.run_git(REPO, HEAD) is None


def test_every_call_is_recorded_in_order_with_its_repo():
    fake = FakeWorkflowSteps({HEAD: "main\n", LIST: None})

    fake.run_git(REPO, HEAD)
    fake.run_git(OTHER, LIST)
    fake.run_git(REPO, HEAD)

    assert fake.calls == [(REPO, HEAD), (OTHER, LIST), (REPO, HEAD)]


def test_an_unscripted_argv_is_a_bug_of_the_test():
    fake = FakeWorkflowSteps({HEAD: "main\n"})

    with pytest.raises(LookupError) as raised:
        fake.run_git(REPO, ("log",))

    assert (str(raised.value), fake.calls) == ("no git answer scripted for ('log',)", [(REPO, ("log",))])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/ports/test_workflow_steps.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'tests.fakes.fake_workflow_steps'`.

- [ ] **Step 3: Write the port and the fake**

Create `unlit/modules/runs/application/ports/workflow_steps.py`:

```python
from pathlib import Path
from typing import Protocol


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow."""

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        """Run `git -C <repo> <argv...>` once; this port knows nothing of what `argv` does.

        Returns git's whole stdout, untouched, when git exited 0, or `None` when git exited non-zero or could not
        start. Raises `ValueError`, its message the workflow's refusal, when `repo` is not absolute or `argv` is empty.
        """
        ...
```

Create `tests/fakes/fake_workflow_steps.py`:

```python
from collections.abc import Mapping
from pathlib import Path


class FakeWorkflowSteps:
    """`WorkflowSteps` answering git from a script keyed by `argv`.

    A `str` or `None` answer is returned on every call with that `argv`, whatever the `repo`. An unscripted `argv`
    raises `LookupError`, a bug of the test and never a git failure. `calls` holds every `(repo, argv)` in order, an
    unscripted one included.
    """

    def __init__(self, answers: Mapping[tuple[str, ...], str | None] | None = None) -> None:
        self.answers: dict[tuple[str, ...], str | None] = dict(answers or {})
        self.calls: list[tuple[Path, tuple[str, ...]]] = []

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        self.calls.append((repo, argv))
        if argv not in self.answers:
            raise LookupError(f"no git answer scripted for {argv!r}")
        return self.answers[argv]
```

- [ ] **Step 4: Run them to verify they pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/ports/test_workflow_steps.py -q`
Expected: PASS (4 tests).

- [ ] **Step 5: Write the failing service table**

Create `tests/modules/runs/application/services/__init__.py` empty (zero bytes).

Create `tests/modules/runs/application/services/test_base_branch_service.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.logic.base_branch import CHECKED_OUT, LOCAL_BRANCHES, ORIGIN_HEAD, branch_probes
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.domain.errors import BaseBranchError

REPO = Path("/w/repo")
SHA = "a" * 40 + "\n"
NO_DEFAULT = (
    "no --base-branch given and /w/repo has no default branch to derive (no origin/HEAD, no commits on the checked-out"
    " branch, no `master`); pass --base-branch. Existing branches: "
)


def heads(name: str) -> tuple[str, ...]:
    return branch_probes(name)[0]


def remote(name: str) -> tuple[str, ...]:
    return branch_probes(name)[1]


def at(*argvs: tuple[str, ...]) -> list[tuple[Path, tuple[str, ...]]]:
    return [(REPO, argv) for argv in argvs]


def resolved(given: dict[tuple[str, ...], str | None], when: tuple[Path, str | None]) -> tuple[object, FakeWorkflowSteps]:
    steps = FakeWorkflowSteps(given)
    try:
        outcome: object = BaseBranchService(steps).resolve(*when)
    except (BaseBranchError, ValueError) as error:
        outcome = (type(error).__name__, str(error))
    return outcome, steps


ROWS = [
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "main\n", heads("main"): SHA}, (REPO, None), "main",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("main")), id="defaults-to-the-checked-out-main"),
    pytest.param({ORIGIN_HEAD: "origin/trunk\n", CHECKED_OUT: "feature\n", heads("trunk"): SHA}, (REPO, None), "trunk",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("trunk")), id="origin-head-wins-over-the-checked-out-branch"),
    pytest.param({ORIGIN_HEAD: "origin/trunk\n", CHECKED_OUT: "main\n", heads("trunk"): None, remote("trunk"): SHA},
                 (REPO, None), "trunk",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("trunk"), remote("trunk")), id="origin-head-on-the-remote-only"),
    pytest.param({ORIGIN_HEAD: "origin/gone\n", CHECKED_OUT: "main\n", heads("gone"): None, remote("gone"): None,
                  heads("main"): SHA},
                 (REPO, None), "main",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("gone"), remote("gone"), heads("main")),
                 id="dangling-origin-head-falls-back"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "master\n", heads("master"): SHA}, (REPO, None), "master",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master")), id="master-checked-out"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): SHA}, (REPO, None), "master",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master")), id="master-when-detached"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "main\n", heads("main"): None, remote("main"): None,
                  heads("master"): None, remote("master"): None, LOCAL_BRANCHES: ""},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("main"), remote("main"), heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="no-default-on-an-unborn-branch"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): None, remote("master"): None,
                  LOCAL_BRANCHES: "develop\nfeature\n"},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "develop, feature"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="no-default-lists-the-branches"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): None, remote("master"): None,
                  LOCAL_BRANCHES: None},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="not-a-git-repository"),
    pytest.param({heads("develop"): SHA}, (REPO, "develop"), "develop",
                 at(heads("develop")), id="explicit-local-branch-kept"),
    pytest.param({heads("release"): None, remote("release"): SHA}, (REPO, "release"), "release",
                 at(heads("release"), remote("release")), id="explicit-remote-branch-kept"),
    pytest.param({heads("release/1.2"): None, remote("release/1.2"): SHA}, (REPO, "release/1.2"), "release/1.2",
                 at(heads("release/1.2"), remote("release/1.2")), id="explicit-slashed-branch-kept"),
    pytest.param({heads("master"): None, remote("master"): None, LOCAL_BRANCHES: "develop\nmain\n"},
                 (REPO, "master"),
                 ("BaseBranchError", "--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main"),
                 at(heads("master"), remote("master"), LOCAL_BRANCHES), id="explicit-missing-refused-listing-branches"),
    pytest.param({heads("master"): None, remote("master"): None, LOCAL_BRANCHES: ""},
                 (REPO, "master"),
                 ("BaseBranchError", "--base-branch 'master' is not a branch of /w/repo; existing branches: none"),
                 at(heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="explicit-missing-in-a-repository-with-no-branches"),
    pytest.param({heads(""): None, remote(""): None, LOCAL_BRANCHES: "main\n"},
                 (REPO, ""),
                 ("BaseBranchError", "--base-branch '' is not a branch of /w/repo; existing branches: main"),
                 at(heads(""), remote(""), LOCAL_BRANCHES), id="explicit-empty-name-refused"),
    pytest.param({}, (Path("repo"), None), ("ValueError", "resolve needs an absolute repo, got PosixPath('repo')"),
                 [], id="relative-repo-refused"),
]


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_resolve(given, when, then, calls):
    outcome, steps = resolved(given, when)
    assert (outcome, steps.calls) == (then, calls)
```

- [ ] **Step 6: Run it to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_base_branch_service.py -q`
Expected: FAIL with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.base_branch_service'`.

- [ ] **Step 7: Implement `BaseBranchService`**

Create `unlit/modules/runs/application/services/base_branch_service.py`:

```python
from pathlib import Path

from unlit.modules.runs.application.logic.base_branch import (
    CHECKED_OUT,
    LOCAL_BRANCHES,
    ORIGIN_HEAD,
    branch_probes,
    derived_names,
    listed_branches,
)
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BaseBranchError


class BaseBranchService:
    """Finds the branch a run starts from, reading the repository through `WorkflowSteps` and changing nothing."""

    def __init__(self, steps: WorkflowSteps) -> None:
        self._steps = steps

    def resolve(self, repo: Path, requested: str | None) -> str:
        """The base branch of a run in the repository at `repo`, an absolute path.

        A branch exists when `refs/heads/<name>` or else `refs/remotes/origin/<name>` verifies. A `requested` name is
        returned as given when it exists. With none requested, `origin/HEAD`'s branch, then the checked-out branch,
        then `master` are tried in that order, and the first that exists is returned. Otherwise raises
        `BaseBranchError` listing the local branches (none when git cannot list them). A relative `repo` raises
        `ValueError` and runs no git. Only read-only git commands run.
        """
        if not repo.is_absolute():
            raise ValueError(f"resolve needs an absolute repo, got {repo!r}")
        if requested is None:
            origin_head = self._steps.run_git(repo, ORIGIN_HEAD)
            checked_out = self._steps.run_git(repo, CHECKED_OUT)
            names = derived_names(origin_head, checked_out)
        else:
            names = (requested,)
        for name in names:
            if any(self._steps.run_git(repo, probe) is not None for probe in branch_probes(name)):
                return name
        raise BaseBranchError(repo, requested, listed_branches(self._steps.run_git(repo, LOCAL_BRANCHES)))
```

(`any` over a generator stops at the first probe that answers a `str`, so a local branch never probes `origin`.)

- [ ] **Step 8: Run it to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_base_branch_service.py -q`
Expected: PASS (16 rows).

- [ ] **Step 9: Run the gates**

Run: `uv run ruff check --fix && uv run ruff check && uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all clean, all passed. If `xarch check --strict` reports a violation, fix the code by its `fix:` line (never
the profile).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py tests/fakes/fake_workflow_steps.py \
  tests/modules/runs/application/ports/__init__.py tests/modules/runs/application/ports/test_workflow_steps.py \
  unlit/modules/runs/application/services/base_branch_service.py \
  tests/modules/runs/application/services/__init__.py tests/modules/runs/application/services/test_base_branch_service.py
git commit -m "feat(runs): WorkflowSteps port, its fake, and BaseBranchService.resolve"
```

---

### Task 3: The test maps and the README

**Files:**
- Create: `docs/project/engine-test-map/test_runs.md`
- Create: `docs/project/engine-test-map/test_base_branch.md`
- Modify: `docs/project/engine-test-map/test_cli.md:3` (the `Source:` line) and `:176-178` (three rows)
- Modify: `docs/project/engine-test-map/README.md` (`test_cli.md` row l. 277 and the total l. 281 of
  `## Milestone 2: the files mapped`; a new section before `## Milestone 5: use cases added to workflow` (l. 1263);
  `## Not yet brought over` rows `5, runs` (l. ~1297) and `5` (l. ~1410))

**Interfaces:**
- Consumes: the test names of Tasks 1-2, exactly:
  `tests/modules/runs/domain/test_errors.py::test_a_base_branch_refusal_names_the_repository_and_the_branches`,
  `tests/modules/runs/application/logic/test_run_id.py::{test_run_id_time_format_keeps_its_value,
  test_mint_run_id_is_the_utc_timestamp_dash_the_short_id, test_mint_run_id_refuses_what_is_not_a_card_id}`,
  `tests/modules/runs/application/logic/test_worktree_path.py::{test_worktree_parts_keep_their_value,
  test_worktree_for_splits_the_branch_into_path_segments, test_worktree_for_refuses_a_relative_repo_dir}`,
  `tests/modules/runs/application/logic/test_base_branch.py::{test_the_git_commands_keep_their_arguments,
  test_derived_names_take_origin_head_then_the_checked_out_branch_then_master, test_listed_branches_are_the_lines_of_the_answer}`,
  `tests/modules/runs/application/ports/test_workflow_steps.py::{test_a_scripted_stdout_is_returned_as_it_is,
  test_a_scripted_failure_is_none, test_every_call_is_recorded_in_order_with_its_repo, test_an_unscripted_argv_is_a_bug_of_the_test}`,
  `tests/modules/runs/application/services/test_base_branch_service.py::test_resolve`.
- Produces: the two maps, checked by `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py`.

- [ ] **Step 1: Write `test_runs.md`**

Create `docs/project/engine-test-map/test_runs.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_runs.py`

Source: `am` at `74cc2a0`, `tests/test_runs.py`, which tests `src/agent_manager/runs.py`. Card `7cccc24d`.

Abbreviations: `RI` is `tests/modules/runs/application/logic/test_run_id.py`, `WP` is
`tests/modules/runs/application/logic/test_worktree_path.py`, `SE` is `tests/modules/runstore/domain/test_errors.py`,
`LF` is `tests/modules/runstore/adapters/test_local_repo_folders.py`.

## Findings

1. `BaseBranchError` and `runstore`'s `RepoDirError` are `RuntimeError`s, not subclasses of a shared `CliError`
   (`runs` may not import `runstore`'s domain; `RepoDirError` already was not one). The envelope keys on the class
   name, so what a person sees does not change; how `runs`' refusals reach the envelope is the `run` command's.
   Closed by card `76c49443`.
2. A folder git cannot read is read as a repository with no branches, so its refusal says `not a branch of <repo>;
   existing branches: none` (as `am`, whose `_git_out` swallowed every `GitError`; `test_resolve` row
   `not-a-git-repository`). None, by design.
3. `worktree_for` and `BaseBranchService.resolve` take an absolute path and refuse a relative one, where `am` resolved
   theirs against the current folder; the profile bans `.resolve()` there, and every `am` caller passes a resolved
   root. The `run` command resolves `--repo-dir` first (through `RepoFolders.locate`), so a missing `--repo-dir` is
   refused as `RepoDirError` before `BaseBranchError`, as in `am`. Closed by card `6770729a`.
4. The adapter `WorkflowModuleSteps`, which carries out `WorkflowSteps.run_git` by sending `workflow`'s `RunGit` once
   (`GitRan(stdout)` → `stdout` untouched, any `GitFailed` → `None`, `StepRefused(message)` → `ValueError(message)`),
   is not built: its import of `unlit.modules.workflow.contract` closes the import cycle `runs → workflow → runstore →
   runs` (`runstore`'s adapters name the run records of `runs`' contract), which `xarch check --strict` refuses. Until
   one edge is cut, `BaseBranchService` is reached only with `FakeWorkflowSteps`, and every later card that puts a
   `runs` adapter over `workflow`'s controller meets the same cycle. Milestone 5, the maintainer's call.

## Where each name went

| `am` name (`am:runs.py` line) | `unlit` place | Why |
|---|---|---|
| `RUN_ID_TIME_FORMAT` (29), `mint_run_id` (167) | `unlit/modules/runs/application/logic/run_id.py` | a pure rule over a card id and a given time |
| `WORKTREE_PARTS` (32), `worktree_for` (177) | `unlit/modules/runs/application/logic/worktree_path.py` | a pure path join; the repository is given absolute (Finding 3) |
| `BaseBranchError` (45) | `unlit/modules/runs/domain/errors.py` | the refusal of the base-branch rule, a `RuntimeError` (Finding 1) |
| `_git_out` (109) | `WorkflowSteps.run_git` (`unlit/modules/runs/application/ports/workflow_steps.py`); the stripping in `unlit/modules/runs/application/logic/base_branch.py` | git runs only through `workflow`; the adapter over its `RunGit` is not built yet (Finding 4) |
| `_branch_exists` (117), `_branch_candidates` (125), `resolve_base_branch` (130) | `BaseBranchService.resolve` (`unlit/modules/runs/application/services/base_branch_service.py`) with `branch_probes`, `derived_names`, `listed_branches` (`logic/base_branch.py`) | the sequence of git calls is a service over the port; the parsing is pure |
| `CliError`, `RepoDirError`, `resolve_repo_dir`, `UnknownRunError`, `unknown_run` | `runstore` (milestone 2) | already brought over |
| the rest (`RunnerFactory`, `gate_context`, `with_harness_override`, the resume selection, the dry-run plan) | card `ad21bc77` (03.5.1.3) | not this card's |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_run_id_time_format_and_worktree_parts_keep_their_values:22` | reshaped | `RI::test_run_id_time_format_keeps_its_value`, `WP::test_worktree_parts_keep_their_value` | one test per file |
| `test_repo_dir_error_is_a_cli_error_is_a_runtime_error:27` | reshaped | `SE::test_unknown_run_and_repo_dir_messages` | row `repo-dir` (a `RuntimeError`); `RepoDirError` is no `CliError` subclass in `unlit` (Finding 1) |
| `test_resolve_repo_dir_returns_the_absolute_directory:32` | reshaped | `LF::test_locate_names_the_real_folder_and_whether_it_is_one` | rows `relative`, `absolute` (milestone 2, `test_cli.md` Findings 9, 10) |
| `test_resolve_repo_dir_refuses_a_missing_directory:40` | reshaped | `LF::test_locate_names_the_real_folder_and_whether_it_is_one`, `SE::test_unknown_run_and_repo_dir_messages` | row `missing`; row `repo-dir` (the exact message) |
| `test_resolve_repo_dir_refuses_a_file:49` | reshaped | `LF::test_locate_names_the_real_folder_and_whether_it_is_one` | row `file` |
| `test_mint_run_id_is_utc_timestamp_dash_short_id:56` | moved | `RI::test_mint_run_id_is_the_utc_timestamp_dash_the_short_id` | row `uppercase-id` added |
| `test_mint_run_id_refuses_a_non_uuid_card_id:61` | moved | `RI::test_mint_run_id_refuses_what_is_not_a_card_id` | the exact message |
| `test_worktree_for_splits_the_branch_into_path_segments:67` | reshaped | `WP::test_worktree_for_splits_the_branch_into_path_segments` | the repo is given absolute (Finding 3) |
| `test_gate_context_shape:73` | left | — | card 03.5.1.3 |
| `test_gate_context_coerces_allow_no_verification_to_bool:82` | left | — | card 03.5.1.3 |
| `test_runner_factory_is_a_keyword_only_protocol:88` | left | — | card 03.5.1.3 |
| `test_runs_source_imports_neither_typer_nor_cli_nor_launcher:98` | left | — | held by `xarch check --strict` (`application/` may import no `cli/` and no library; `tests/architecture/test_rules.py` runs it) |
| `test_importing_runs_loads_neither_typer_nor_cli:112` | left | — | held by `xarch check --strict` (`application/` may import no `cli/` and no library; `tests/architecture/test_rules.py` runs it) |
| `test_cli_re_exports_the_moved_name_as_the_same_object:144` | left | — | no `cli` re-export exists: `cli/` reaches `runs` through its controller and `contract/` (the profile) |
| `test_unknown_run_names_the_run_and_the_listing_command:150` | reshaped | `SE::test_unknown_run_and_repo_dir_messages` | row `machine-wide` (`unlit runs --all-projects`; milestone 2) |
| `test_cli_error_subclasses_share_the_moved_base:160` | left | — | card 03.5.1.3 |
| `test_default_runner_factory_stays_in_cli:168` | left | — | card 03.5.1.3 |
| `test_resume_error_types_are_defined_in_runs:176` | left | — | card 03.5.1.3 |
| `test_dry_run_plan_is_a_plain_dataclass_of_levels_then_integrate:229` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan:240` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_bounds_each_level_by_the_passed_max_concurrent:304` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_checks_for_blocker_cycles_first:319` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from:331` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_accepts_a_one_shot_iterator:346` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_over_an_empty_census:353` | left | — | card 03.5.1.3 |
| `test_compute_dry_run_plan_runs_in_a_fresh_interpreter_that_imported_runs_first:364` | left | — | card 03.5.1.3 |
| `test_cli_dry_run_payload_delegates_the_plan_to_runs:379` | left | — | card 03.5.7.2 |
| `test_cli_dry_run_payload_is_the_plan_wrapped_in_the_envelope:408` | left | — | card 03.5.7.2 |
| `test_checkpoint_resume_phase_stays_in_cli:427` | left | — | card 03.5.1.3 |
| `test_with_harness_override_none_keeps_the_run:446` | left | — | card 03.5.1.3 |
| `test_with_harness_override_replaces_both_values_wholesale:460` | left | — | card 03.5.1.3 |
| `test_with_harness_override_copies_the_map:475` | left | — | card 03.5.1.3 |
| — | added | `WP::test_worktree_for_refuses_a_relative_repo_dir` | a relative repository is refused (Finding 3) |
````

Check the count: 32 `am` rows (9 not `left`, 23 `left`) and 1 `added` row.

- [ ] **Step 2: Write `test_base_branch.md`**

Create `docs/project/engine-test-map/test_base_branch.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_base_branch.py`

Source: `am` at `74cc2a0`, `tests/test_base_branch.py`, which tests `src/agent_manager/runs.py`'s
`resolve_base_branch` (l. 130-164). Card `7cccc24d`.

Abbreviations: `BS` is `tests/modules/runs/application/services/test_base_branch_service.py`, `BB` is
`tests/modules/runs/application/logic/test_base_branch.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `RE` is `tests/modules/runs/domain/test_errors.py`.

## Findings

1. The refusal of a missing `--base-branch` as an `ok: false` envelope of type `BaseBranchError` with exit 1, before
   any run folder, journal line, branch or worktree exists, for the eight run kinds of `am`'s `REFUSED_RUNS`. Closed
   by card `76c49443`.
2. A milestone dry run without `--base-branch` plans against the derived default (`"base": "main"`). Closed by card
   `f809f3cb`.
3. Every base-branch row scripts git's answers through `FakeWorkflowSteps`; that real git answers those four commands
   as scripted (exit 1 for a missing ref, `origin/<name>` from `symbolic-ref --short`) is proved by `workflow`'s
   `GitCli` and `RunGit` tests and by the replay. Milestone 5 (the replay, story S9).

## Where each name went

As in [test_runs.md](test_runs.md#where-each-name-went): `resolve_base_branch` and its helpers are
`BaseBranchService.resolve` with the rules of `logic/base_branch.py`, over the port `WorkflowSteps`.

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_repository_whose_default_branch_is_main_defaults_to_main:39` | reshaped | `BS::test_resolve` | row `defaults-to-the-checked-out-main` |
| `test_origin_head_wins_over_the_checked_out_branch:43` | reshaped | `BS::test_resolve` | row `origin-head-wins-over-the-checked-out-branch` |
| `test_a_dangling_origin_head_falls_back_to_the_checked_out_branch:53` | reshaped | `BS::test_resolve` | row `dangling-origin-head-falls-back` |
| `test_master_is_used_only_when_it_exists:60` | reshaped | `BS::test_resolve` | rows `master-checked-out`, `master-when-detached`, `no-default-on-an-unborn-branch` |
| `test_an_explicit_existing_branch_is_kept:69` | reshaped | `BS::test_resolve` | row `explicit-local-branch-kept` |
| `test_an_explicit_missing_branch_is_refused_listing_the_candidates:76` | reshaped | `BS::test_resolve`, `RE::test_a_base_branch_refusal_names_the_repository_and_the_branches` | row `explicit-missing-refused-listing-branches`; the message by itself |
| `test_a_missing_base_branch_is_refused_in_preflight_and_leaves_nothing:100` | left | — | card 03.5.8.5: the envelope (type `BaseBranchError`, exit 1) and the empty data folder need the `run` command; the read-only half is `test_resolve`'s `calls` column (Finding 1) |
| `test_a_milestone_dry_run_without_base_branch_plans_against_the_default:120` | left | — | card 03.5.7.2: needs the dry run (Finding 2) |

## Added

| `unlit` test | what it adds |
|---|---|
| `BS::test_resolve` | row `origin-head-on-the-remote-only`: `origin/HEAD`'s branch exists only on `origin` |
| `BS::test_resolve` | row `master-when-detached`: a detached `HEAD` falls to `master` |
| `BS::test_resolve` | row `no-default-lists-the-branches`: the derived refusal lists the local branches |
| `BS::test_resolve` | row `not-a-git-repository`: every git command fails, the refusal lists `none` (`test_runs.md` Finding 2) |
| `BS::test_resolve` | row `explicit-remote-branch-kept`: a requested branch only on `origin` is kept |
| `BS::test_resolve` | row `explicit-slashed-branch-kept`: a requested `release/1.2` only on `origin` is kept |
| `BS::test_resolve` | row `explicit-missing-in-a-repository-with-no-branches`: the refusal lists `none` |
| `BS::test_resolve` | row `explicit-empty-name-refused`: `""` is refused as a name |
| `BS::test_resolve` | row `relative-repo-refused`: a relative repository runs no git (`test_runs.md` Finding 3) |
| `BB::test_the_git_commands_keep_their_arguments` | the four git commands' arguments |
| `BB::test_derived_names_take_origin_head_then_the_checked_out_branch_then_master` | the derived order, stripping and the `origin/` prefix |
| `BB::test_listed_branches_are_the_lines_of_the_answer` | the branch listing |
| `WS::test_a_scripted_stdout_is_returned_as_it_is` | the fake honours the port |
| `WS::test_a_scripted_failure_is_none` | the fake honours the port |
| `WS::test_every_call_is_recorded_in_order_with_its_repo` | the fake records each call |
| `WS::test_an_unscripted_argv_is_a_bug_of_the_test` | an unscripted git call is a `LookupError` |
````

Check the count: 8 `am` rows (6 not `left`, 2 `left`) and 16 added.

- [ ] **Step 3: Update `test_cli.md`**

In `docs/project/engine-test-map/test_cli.md`, line 3 becomes:

```markdown
Source: `am` at `74cc2a0`, `tests/test_cli.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d`.
```

Replace the three rows (l. 176-178):

```markdown
| `test_mint_run_id_is_the_timestamp_and_the_cards_short_id:113` | left | | `run`: milestone 5 |
| `test_mint_run_id_refuses_something_that_is_not_a_card_id:121` | left | | `run`: milestone 5 |
| `test_worktree_for_is_absolute_and_under_dot_claude_worktrees:126` | left | | `run`: milestone 5 |
```

with:

```markdown
| `test_mint_run_id_is_the_timestamp_and_the_cards_short_id:113` | reshaped | `tests/modules/runs/application/logic/test_run_id.py::test_mint_run_id_is_the_utc_timestamp_dash_the_short_id` | `mint_run_id` is `runs`' logic (card `7cccc24d`) |
| `test_mint_run_id_refuses_something_that_is_not_a_card_id:121` | reshaped | `tests/modules/runs/application/logic/test_run_id.py::test_mint_run_id_refuses_what_is_not_a_card_id` | the exact message |
| `test_worktree_for_is_absolute_and_under_dot_claude_worktrees:126` | reshaped | `tests/modules/runs/application/logic/test_worktree_path.py::test_worktree_for_splits_the_branch_into_path_segments` | rows `nested`, `flat`, `deep`, each asserting `is_absolute()` |
```

- [ ] **Step 4: Update the README's milestone-2 counts**

In `docs/project/engine-test-map/README.md`, replace (l. 277):

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56` | 648 | 231 | 417 | 0 |
```

with:

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py` | `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d` | 648 | 234 | 414 | 0 |
```

and the milestone-2 total (l. 281):

```markdown
| **Total** | | | 1403 | 872 | 531 | 168 |
```

with:

```markdown
| **Total** | | | 1403 | 875 | 528 | 168 |
```

(Before editing, confirm with `grep -c '| left |' docs/project/engine-test-map/test_cli.md` before and after that the
`left` count drops by exactly 3.)

- [ ] **Step 5: Add `## Milestone 5: the files mapped` to the README**

Insert just before the line `## Milestone 5: use cases added to workflow`:

```markdown
## Milestone 5: the files mapped

Counted as in milestone 2 (`Added` counts the `added` rows of `## Tests` plus the rows of `## Added`). Each later
milestone-5 card that maps an `am` test file adds its row here, or updates the row of a file it maps in part.

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d` | 32 | 9 | 23 | 1 |
| [test_base_branch.md](test_base_branch.md) | `tests/test_base_branch.py` | `7cccc24d` | 8 | 6 | 2 | 16 |

```

- [ ] **Step 6: Update `## Not yet brought over`**

In the source table, row `| 5, `runs` | ...`, replace the text `` `runs.py`, `` with:

```markdown
`runs.py`'s `RunnerFactory`, `with_harness_override`, `gate_context`, the resume selection and the dry-run plan (l. 187-431),
```

In the test-file table, the row:

```markdown
| 5 | `tests/test_bases.py`, `tests/test_base_branch.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py` |
```

becomes:

```markdown
| 5 | `tests/test_bases.py`, `tests/test_comments.py`, `tests/test_integration.py`, `tests/test_orchestrate.py`, `tests/test_runs.py` (its card 03.5.1.3 and 03.5.7.2 rows) |
```

- [ ] **Step 7: Run the map meta-tests**

Run: `timeout 300 uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: PASS. If `test_every_map_row_names_a_test_that_exists` reports a reference, fix the spelling in the map so it
names the test exactly as Tasks 1-2 wrote it; if `test_every_finding_names_what_closes_it` reports a line, make that
entry's last sentence exactly its closing (`Closed by card `...`.`, `None, by design.`, `Milestone 5 (...).`).

- [ ] **Step 8: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all clean, all passed.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_runs.md docs/project/engine-test-map/test_base_branch.md \
  docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): test_runs and test_base_branch maps, milestone 5 files mapped"
```

---

## Self-review against the spec

- §4.1 `BaseBranchError` → Task 1 Steps 1-4 (both texts, fields, tuple branches, `RuntimeError` not `ValueError`).
- §4.2 `mint_run_id` → Task 1 Steps 5-8. §4.3 `worktree_for` → Steps 9-12. §4.4 rules → Steps 13-16.
- §4.5 port → Task 2 Step 3 (only `run_git`). §4.6 adapter and §5.5 → withdrawn by spec §9 (Choice 7; `test_runs.md`
  Finding 4 in Task 3). §4.7 service → Task 2 Steps 5-8; every row
  asserts the full `calls` list (order, read-only); the 15 rows of §5.7 plus `explicit-slashed-branch-kept`.
- §5.1-5.4, 5.6, 5.7 → Tasks 1-2, each table with the spec's ids.
- §5.6 fake contract (str/None on every call, `LookupError` text, calls recorded including unscripted) → Task 2 Step 3.
- §3 placement and the empty `__init__.py` files of `ports/` and `services/` → Task 2 (no `adapters/` test folder: spec §9).
- §6.1-6.4 maps, findings, `test_cli.md`, README → Task 3, plus spec §9's Finding 4; no `engine-deviations.md` entry (Global Constraints).
- §7 out of scope: no controller, contract, cli or bootstrap change in any task.
- Names checked across tasks: `BaseBranchError`, `ORIGIN_HEAD`, `CHECKED_OUT`, `LOCAL_BRANCHES`, `branch_probes`,
  `derived_names`, `listed_branches`, `WorkflowSteps.run_git`, `FakeWorkflowSteps.calls`, `BaseBranchService.resolve`,
  and no task names `WorkflowModuleSteps` in code; the map references match the test function names of Tasks 1-2.
- §9 amendment → Choice 7, the Architecture line, Task 3's Finding 4, the `_git_out` row and the 16 added rows.
<!-- task-pipeline: validated -->
