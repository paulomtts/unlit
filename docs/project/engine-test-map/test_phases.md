# Test map: `am` `tests/workflow/test_phases.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_phases.py`, which tests `src/agent_manager/workflow/phases.py`. Card
`a7d41c09`.

## Findings

1. `Workflow.validate()` no longer loads roles. The caller passes `role_errors`, one entry per role that failed to
   load. `DeclaredWorkflowsService.check` is that caller: it loads each role through `RoleFiles` and passes every
   `RoleBundleError` as `role_errors`, and
   `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_a_role_that_does_not_load_is_refused`
   proves that a role with no bundle is refused at the earliest phase that names it. That `PackagedRoleFiles` raises
   `RoleBundleError` and honours a root is proved by `tests/modules/workflow/adapters/test_packaged_role_files.py`.
   Closed by card `6eaf7a21`.
2. `Workflow.validate()` no longer reads `prompt.INPUT_NAMES`. The caller passes `input_names`. The tests use a
   stand-in set (`card`, `explore`, `branch`). The real set is the keys of `am:prompt.py:326-340` (`card`,
   `parent_story`, `repo_docs`, `explore`, `verification`, `spec_path`, `plan_path`, `branch`, `base_branch`,
   `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it is now `INPUT_NAMES` in
   `unlit/modules/workflow/application/logic/prompt.py` (card `d461183c`). `DeclaredWorkflowsService.check` passes it,
   and `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_the_real_resolver_table_is_checked`
   proves that an input only the real table holds (`merge_tip`) passes. Closed by card `6eaf7a21`.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `LAUNCHER_MARGIN`, `DEFAULT_AGENT_TIMEOUT` (new), `Goto`, `Retry`, `Step`, `AgentPhase`, `Workflow`, `_qual` | `unlit/modules/workflow/domain/phases.py` |
| `WorkflowError` | `unlit/modules/workflow/domain/errors.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_phases_module_never_imports_pygents:40` | left | — | the profile gives `domain/` only the `pydantic` library; `xarch check --strict`, which the guard test `tests/architecture/test_rules.py` runs, refuses a `pygents` import there. The docstring sentence it also asserts is not carried, because docstrings state the contract only |
| `test_defaults_match_the_declared_shape:52` | moved | `tests/modules/workflow/domain/test_phases.py::test_defaults_match_the_declared_shape` | adds that two `Step`s do not share one `args` dict; the agent phase's default timeout is `DEFAULT_TIMEOUT` plus `LAUNCHER_MARGIN`, not 30 minutes ([engine-deviations.md](../engine-deviations.md)) |
| `test_phase_model_is_frozen:62` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_each_record_is_frozen` | a table; `setattr` instead of `# type: ignore`; adds the `Goto` and `Retry` rows |
| `test_phase_names_and_lookup:71` | moved | `tests/modules/workflow/domain/test_phases.py::test_phase_names_and_lookup` | |
| `test_unknown_phase_lookup_lists_known_names:78` | moved | `tests/modules/workflow/domain/test_phases.py::test_unknown_phase_lookup_lists_known_names` | |
| `test_workflow_error_names_the_phase:84` | moved | `tests/modules/workflow/domain/test_errors.py::test_a_workflow_error_names_the_phase` | |
| `test_valid_workflow_passes:92` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_a_valid_workflow_passes` | passes `input_names` and `role_errors={}` (Findings 1, 2) |
| `test_validate_refuses:112` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_validate_refuses[duplicate, skip_to to itself, when without skip_to, skip_to without when, goto to a later phase, goto with zero loops, role does not load, unknown input, timeout equal to the launcher, skip_to to an earlier phase, skip_to to an unknown phase, goto to itself, goto to an unknown phase]` | the role row gives a `role_errors` entry instead of a missing bundle (Finding 1) |
| `test_duplicate_is_checked_before_any_other_rule:118` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_duplicate_is_checked_before_any_other_rule` | the bad role is a `role_errors` entry |
| `test_when_without_skip_to_names_both_fields:125` | moved | `tests/modules/workflow/domain/test_phases.py::test_when_without_skip_to_names_both_fields` | |
| `test_an_earlier_phase_name_is_a_valid_input:131` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_earlier_phase_name_is_a_valid_input` | |
| `test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input:135` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input` | `"design"` is outside the stand-in set (Finding 2) |
| `test_an_input_naming_a_later_or_same_phase_is_refused:141` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_input_naming_a_later_or_same_phase_is_refused` | |
| `test_role_failure_is_chained_and_honours_role_root:150` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained` | the chaining is proved here; the `role_root` half is left for S5 and milestone 4 (Finding 1) |
| `test_timeout_just_above_the_launcher_passes:160` | moved | `tests/modules/workflow/domain/test_phases.py::test_timeout_just_above_the_launcher_passes` | |
| `test_digest_is_stable_and_sensitive:167` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_digest_is_stable` and `tests/modules/workflow/domain/test_phases.py::test_digest_is_sensitive[reorder, rename, gate swap, retry, timeout, role, inputs]` | the loop is a table |
| `test_digest_is_a_sha256_hex_string:183` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_is_a_sha256_hex_string` | |
| `test_digest_changes_when_skip_to_or_on_fail_is_retargeted:188` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_changes_when_skip_to_or_on_fail_is_retargeted` | |
| `test_digest_ignores_args_order:201` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_ignores_args_order` | |
| `test_digest_covers_every_step_field:227` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_covers_every_step_field[run, best_effort, when, gates]` | |
| `test_digest_covers_every_agent_field:238` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_covers_every_agent_field[result, writes, gates]` | |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_the_launcher_margin_is_five_minutes` | `am` pins it only in `test_declared.py`, which is left |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_a_role_absent_from_role_errors_counts_as_loading` | pins the new parameter's contract |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_the_first_fault_in_declared_order_is_reported` | four rows; pins that values-in kept `am`'s order of checks |
