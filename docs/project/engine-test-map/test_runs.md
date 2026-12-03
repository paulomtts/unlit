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
