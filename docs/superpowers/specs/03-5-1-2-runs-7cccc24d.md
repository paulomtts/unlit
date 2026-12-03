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
