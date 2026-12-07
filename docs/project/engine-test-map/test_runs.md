# Test map: `am` `tests/test_runs.py`

Source: `am` at `74cc2a0`, `tests/test_runs.py`, which tests `src/agent_manager/runs.py`. Cards `7cccc24d`, `ad21bc77`, `37e1719b`.

Abbreviations: `RI` is `tests/modules/runs/application/logic/test_run_id.py`, `WP` is
`tests/modules/runs/application/logic/test_worktree_path.py`, `SE` is `tests/modules/runstore/domain/test_errors.py`,
`LF` is `tests/modules/runstore/adapters/test_local_repo_folders.py`, `RE` is `tests/modules/runs/domain/test_errors.py`,
`DR` is `tests/modules/runs/domain/test_dry_run.py`, `GC` is `tests/modules/runs/application/logic/test_gate_context.py`,
`HO` is `tests/modules/runs/application/logic/test_harness_override.py`, `DP` is
`tests/modules/runs/application/logic/test_dry_run_plan.py`, `IO` is
`tests/modules/runs/application/logic/test_integration_order.py`, `CC` is
`tests/modules/runs/application/logic/test_continuable_checkpoint.py`, `PY` is
`tests/modules/runs/application/logic/test_dry_run_payload.py`.

## Findings

1. `BaseBranchError` and `runstore`'s `RepoDirError` are `RuntimeError`s, not subclasses of a shared `CliError`
   (`runs` may not import `runstore`'s domain; `RepoDirError` already was not one). The envelope keys on the class
   name, so what a person sees does not change; how `runs`' refusals reach the envelope is the `run` command's refusal table
   (`tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`).
   Closed by card `76c49443`.
2. A folder git cannot read is read as a repository with no branches, so its refusal says `not a branch of <repo>;
   existing branches: none` (as `am`, whose `_git_out` swallowed every `GitError`; `test_resolve` row
   `not-a-git-repository`). None, by design.
3. `worktree_for` and `BaseBranchService.resolve` take an absolute path and refuse a relative one, where `am` resolved
   theirs against the current folder; the profile bans `.resolve()` there, and every `am` caller passes a resolved
   root. `Settle` locates `--repo-dir` through `RunRecords.locate` before it reads anything else
   (`tests/modules/runs/application/test_settle.py::test_settle` row `repo-dir`,
   `tests/modules/runs/application/services/test_run_flags_service.py::test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git`), so a
   missing `--repo-dir` is refused as `RepoDirError` before any profile is read; `Settle` resolves the base branch at the
   located root after the locate (`tests/modules/runs/application/test_settle.py::test_settle` row
   `repo-dir-before-base`,
   `tests/modules/runs/application/services/test_run_flags_service.py::test_the_base_asked_is_the_settled_one_at_the_located_root`),
   so `RepoDirError` comes before `BaseBranchError`, as in `am`. Closed by card `76c49443`.
4. `WorkflowSteps.run_git` sends `workflow`'s `RunGit` once (`GitRan(stdout)` → `stdout` untouched, any `GitFailed` →
   `None`, `StepRefused(message)` → `ValueError(message)`). Its adapter cannot live in `runs`, since an import of
   `unlit.modules.workflow.contract` there closes the import cycle `runs → workflow → runstore → runs` (`runstore`'s
   adapters name the run records of `runs`' contract), which `xarch check --strict` refuses; it is
   `WorkflowControllerSteps` in `unlit/bootstrap/`, as every `runs` adapter over another engine module is. Closed by
   card `67fd98f3`: `tests/acceptance/test_composition.py::test_the_runs_steps_adapter_runs_git_through_workflow` and
   `::test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error` prove the three answers through the
   real wiring.
5. `RunnerFactory` is not brought over: the card run builds its driver from the recorded run row through
   `DriverFactory` (`test_card_run_service.py::test_the_driver_is_built_once_from_the_recorded_started_run` proves the
   launcher, the warning and the timeouts reach it); turning that row's config into `workflow`'s `AgentSettings` is
   the walker adapter's. Closed by card `67fd98f3`: `WorkflowSubtaskWalker` turns the recorded row's config into
   `AgentSettings`, in `unlit/bootstrap/` (its tests lie in no tier), run through the real wiring by
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.
6. `continuable_checkpoint` is split: the judgment (`pending_phase`, `is_continuable`) is here; the read of the latest
   open checkpoint of a card across runs, for the task workflow, and the return of that row (`runstore`'s contract has
   no such use case yet) belong to the resume helpers, which add the read to a `runs` port and the use case to
   `runstore`'s contract. `test_cli.md`'s row `test_continuable_checkpoint_is_the_open_matching_row_or_none:8751` stays
   `left` until then. Closed by card `8742a042`.
7. `NotResumableError` and `CheckpointMismatchError` are `RuntimeError`s, and `CheckpointMismatchError` is not a
   subclass of `workflow`'s `CheckpointMismatch` (a `workflow` domain name `runs` may not import; `workflow` answers a
   mismatch with the result `CheckpointMismatched`). The envelope keys on the class name, so what a person sees does not
   change. The command's table names both
   (`tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning` row
   `checkpoint-mismatched`; `tests/cli/commands/test_resume.py::test_resume_renders_the_controllers_answer` row
   `refused`). Closed by card `76c49443`.
8. `integration_branch` and `merge_order` (`am`'s `integration.py` l. 73-98) land in `logic/integration_order.py`
   because the dry-run plan needs them; the milestone's integration reuses them and maps their `test_integration` rows.
   Closed by card `da5cbc72`.
9. `select_resumable`'s refusals name `unlit status <id>` where `am` named `agent-manager status <id>` (P3 §5); the
   replay's `as_unlit` renames the word `am`, not `agent-manager`, so `contract_resume`'s recorded refusal differs.
   Closed by [engine-deviations.md](../engine-deviations.md#resumes-refusals-name-unlit-status).

## Where each name went

| `am` name (`am:runs.py` line) | `unlit` place | Why |
|---|---|---|
| `RUN_ID_TIME_FORMAT` (29), `mint_run_id` (167) | `unlit/modules/runs/application/logic/run_id.py` | a pure rule over a card id and a given time |
| `WORKTREE_PARTS` (32), `worktree_for` (177) | `unlit/modules/runs/application/logic/worktree_path.py` | a pure path join; the repository is given absolute (Finding 3) |
| `BaseBranchError` (45) | `unlit/modules/runs/domain/errors.py` | the refusal of the base-branch rule, a `RuntimeError` (Finding 1) |
| `_git_out` (109) | `WorkflowSteps.run_git` (`unlit/modules/runs/application/ports/workflow_steps.py`); the stripping in `unlit/modules/runs/application/logic/base_branch.py` | git runs only through `workflow`; the adapter over its `RunGit` is `WorkflowControllerSteps` in `unlit/bootstrap/` (Finding 4) |
| `_branch_exists` (117), `_branch_candidates` (125), `resolve_base_branch` (130) | `BaseBranchService.resolve` (`unlit/modules/runs/application/services/base_branch_service.py`) with `branch_probes`, `derived_names`, `listed_branches` (`logic/base_branch.py`) | the sequence of git calls is a service over the port; the parsing is pure |
| `CliError`, `RepoDirError`, `resolve_repo_dir`, `UnknownRunError`, `unknown_run` | `runstore` (milestone 2) | already brought over |
| `NotResumableError` (73), `CheckpointMismatchError` (83) | `unlit/modules/runs/domain/errors.py` | the two refusals of `resume`, `RuntimeError`s (Finding 7) |
| `RunnerFactory` (187) | not brought over | the phase runner is built inside `workflow` (Finding 5) |
| `HarnessOverride` (206), `with_harness_override` (213) | `unlit/modules/runs/application/logic/harness_override.py` | a pure copy of the run record |
| `gate_context` (228) | `unlit/modules/runs/application/logic/gate_context.py` | a pure value of its two arguments |
| `select_resumable` (248), `orphan_attempts` (296) | `unlit/modules/runs/application/logic/resume_selection.py` | pure rules over the run tree |
| `continuable_checkpoint` (315) | `pending_phase`, `is_continuable` in `unlit/modules/runs/application/logic/continuable_checkpoint.py` | the judgment only; the read is the resume helpers' (Finding 6) |
| `DryRunPlan` (333) | `unlit/modules/runs/domain/dry_run.py` | a value |
| `compute_dry_run_plan` (346) | `unlit/modules/runs/application/logic/dry_run_plan.py` | pure over the census |
| `integration.integration_branch` (`am:integration.py` 73), `integration.merge_order` (78) | `unlit/modules/runs/application/logic/integration_order.py` | the dry-run plan needs them (Finding 8) |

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
| `test_gate_context_shape:73` | moved | `GC::test_gate_context_binds_the_four_gate_parameters` | rows `one-command`, `a-tuple-of-two`, `no-commands` |
| `test_gate_context_coerces_allow_no_verification_to_bool:82` | reshaped | `GC::test_gate_context_reads_allow_no_verification_as_a_bool` | four rows |
| `test_runner_factory_is_a_keyword_only_protocol:88` | left | — | not brought over: the phase runner is built inside `workflow` (Finding 5) |
| `test_runs_source_imports_neither_typer_nor_cli_nor_launcher:98` | left | — | held by `xarch check --strict` (`application/` may import no `cli/` and no library; `tests/architecture/test_rules.py` runs it) |
| `test_importing_runs_loads_neither_typer_nor_cli:112` | left | — | held by `xarch check --strict` (`application/` may import no `cli/` and no library; `tests/architecture/test_rules.py` runs it) |
| `test_cli_re_exports_the_moved_name_as_the_same_object:144` | left | — | no `cli` re-export exists: `cli/` reaches `runs` through its controller and `contract/` (the profile) |
| `test_unknown_run_names_the_run_and_the_listing_command:150` | reshaped | `SE::test_unknown_run_and_repo_dir_messages` | row `machine-wide` (`unlit runs --all-projects`; milestone 2) |
| `test_cli_error_subclasses_share_the_moved_base:160` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error` | `RuntimeError`, no `CliError` (Findings 1, 7); `HANDLED` is `tests/cli/commands/test_run.py::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`'s table |
| `test_default_runner_factory_stays_in_cli:168` | left | — | no runner factory in `unlit` (Finding 5); `runs` imports no `cli/`, held by `xarch check --strict` |
| `test_resume_error_types_are_defined_in_runs:176` | reshaped | `RE::test_a_resume_refusal_carries_its_message_and_is_a_runtime_error`, `RE::test_the_resume_refusals_are_distinct_types` | not a `workflow` `CheckpointMismatch` (Finding 7) |
| `test_dry_run_plan_is_a_plain_dataclass_of_levels_then_integrate:229` | reshaped | `DR::test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate` | the plan lives in `domain/`, its computation in `logic/` |
| `test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan:240` | moved | `DP::test_compute_dry_run_plan_computes_levels_bases_roots_and_the_integrate_plan` | |
| `test_compute_dry_run_plan_bounds_each_level_by_the_passed_max_concurrent:304` | moved | `DP::test_compute_dry_run_plan_bounds_each_level_by_max_concurrent` | |
| `test_compute_dry_run_plan_checks_for_blocker_cycles_first:319` | moved | `DP::test_compute_dry_run_plan_checks_for_blocker_cycles_first` | |
| `test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from:331` | moved | `DP::test_compute_dry_run_plan_marks_only_merged_roots_with_merged_from` | |
| `test_compute_dry_run_plan_accepts_a_one_shot_iterator:346` | moved | `DP::test_compute_dry_run_plan_accepts_a_one_shot_iterator` | |
| `test_compute_dry_run_plan_over_an_empty_census:353` | moved | `DP::test_compute_dry_run_plan_over_an_empty_census` | |
| `test_compute_dry_run_plan_runs_in_a_fresh_interpreter_that_imported_runs_first:364` | left | — | no import cycle to guard: the plan imports only `runs`' own logic; the layering is held by `xarch check --strict` |
| `test_cli_dry_run_payload_delegates_the_plan_to_runs:379` | reshaped | `PY::test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done` | behaviour, not a source scan |
| `test_cli_dry_run_payload_is_the_plan_wrapped_in_the_envelope:408` | moved | `PY::test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done` | |
| `test_checkpoint_resume_phase_stays_in_cli:427` | reshaped | `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py::test_checkpoint_resume_phase` | lives in `runs`' logic, not a `cli` re-export |
| `test_with_harness_override_none_keeps_the_run:446` | moved | `HO::test_no_override_keeps_the_run_itself` | |
| `test_with_harness_override_replaces_both_values_wholesale:460` | moved | `HO::test_an_override_replaces_both_recorded_timeouts_wholesale` | |
| `test_with_harness_override_copies_the_map:475` | moved | `HO::test_the_override_map_is_copied` | |
| — | added | `WP::test_worktree_for_refuses_a_relative_repo_dir` | a relative repository is refused (Finding 3) |
| — | added | `GC::test_gate_context_hands_a_new_list` | changing the answer never changes the commands given |
| — | added | `IO::test_the_integration_branch_is_the_prefix_dash_integrate` | rows `m3`, `nested` (Finding 8) |
| — | added | `IO::test_merge_order_pairs_each_story_with_subtasks_with_its_tip_in_integrate_order` | blocker first, census order, done stories kept, an empty story left out, a one-shot iterator (Finding 8) |
| — | added | `DP::test_a_story_blocked_by_a_finished_story_roots_on_its_tip` | the done story is not dispatched, still roots its dependent and joins the merge order |
| — | added | `DP::test_compute_dry_run_plan_refuses_a_relative_repo_dir` | `worktree_for`'s refusal (Finding 3) |
| — | added | `CC::test_pending_phase_is_the_turn_in_flight_else_the_queue_head` | the next turn of a saved agent (Finding 6) |
| — | added | `CC::test_pending_phase_refuses_a_turn_without_a_phase` | `KeyError` (Finding 6) |
| — | added | `CC::test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left` | the digest is judged first (Finding 6) |
