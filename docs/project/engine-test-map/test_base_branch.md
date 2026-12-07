# Test map: `am` `tests/test_base_branch.py`

Source: `am` at `74cc2a0`, `tests/test_base_branch.py`, which tests `src/agent_manager/runs.py`'s
`resolve_base_branch` (l. 130-164). Card `7cccc24d`.

Abbreviations: `BS` is `tests/modules/runs/application/services/test_base_branch_service.py`, `BB` is
`tests/modules/runs/application/logic/test_base_branch.py`, `WS` is
`tests/modules/runs/application/ports/test_workflow_steps.py`, `RE` is `tests/modules/runs/domain/test_errors.py`.

## Findings

1. The refusal of a missing `--base-branch` is `SettleRefused("BaseBranchError", ...)` from `Settle`, before anything
   is written (`tests/modules/runs/application/test_settle.py::test_settle` row `base-missing`), and the command prints
   it as the envelope at exit 3 with `Run` never called
   (`tests/cli/commands/test_run.py::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` row
   `base-branch`). Closed by card `76c49443`.
2. A milestone dry run without `--base-branch` plans against the derived default: `Settle` resolves it
   (`tests/modules/runs/application/test_settle.py::test_settle` row `base-derived`) and the command hands it to the
   dry run (`tests/cli/commands/test_run.py::test_the_settled_values_reach_run` row
   `dry-run-keeps-the-settled-values`). Closed by card `76c49443`.
3. Every base-branch row scripts git's answers through `FakeWorkflowSteps`; that real git answers those commands as
   scripted (exit 1 for a missing ref, `origin/<name>` from `symbolic-ref --short`) is proved by
   `tests/git/modules/workflow/adapters/test_git_cli.py::test_the_local_branch_lookup_answers_for_local_branches_only`,
   `::test_the_short_symbolic_ref_lookups_of_a_base_branch` and its `for-each-ref` rows, and a card run with no
   `--base-branch` derives one through the real wiring. Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring`.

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
| `test_a_missing_base_branch_is_refused_in_preflight_and_leaves_nothing:100` | reshaped | `tests/modules/runs/application/test_settle.py::test_settle`, `tests/cli/commands/test_run.py::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called`, `tests/modules/runs/application/services/test_run_flags_service.py::test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git` | rows `base-missing`, `base-branch`; the exit is 3, as in `am`; no git runs before the locate |
| `test_a_milestone_dry_run_without_base_branch_plans_against_the_default:120` | reshaped | `tests/modules/runs/application/test_settle.py::test_settle`, `tests/cli/commands/test_run.py::test_the_settled_values_reach_run`, `tests/modules/runs/application/services/test_dry_run_service.py::test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip` | rows `base-derived`, `dry-run-keeps-the-settled-values` |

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
