# Test map: `am` `tests/workflow/test_declared.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_declared.py`, which tests `src/agent_manager/workflow/task.py` and
`src/agent_manager/workflow/integrate.py`. Cards `a7d41c09`, `6eaf7a21`, `b71967cd`.

## Findings

1. **`LAUNCHER_TIMEOUT` is derived from dispatch's `DEFAULT_TIMEOUT`.** It was declared as
   `timedelta(seconds=1800)` in `unlit/modules/workflow/application/logic/agent_timeout.py`, because dispatch's
   `DEFAULT_TIMEOUT` was not in card `6eaf7a21`'s base; it is now `timedelta(seconds=DEFAULT_TIMEOUT)`, as in `am`, and
   `L::test_the_launcher_timeout_is_dispatchs_default_timeout` proves the two agree (row 34). Closed by card
   `b71967cd`.
2. **One test checks the declared workflows against the shipped bundles.** `S` builds the service as `bootstrap/` does,
   over the `PackagedRoleFiles` of the shipped `bundles/`: `S::test_both_workflows_pass_the_check` loads every role of
   `task()` and `integrate()`, and `S::test_the_declared_roles_are_the_eight_shipped_roles` names them. Closed by card
   `facfc1db`.
3. **The workflows are built by a service, from bound methods.** Every step is a method of a service that holds ports,
   so `TASK` and `INTEGRATE` are `DeclaredWorkflowsService.task()` and `.integrate()`, not module constants. The
   digest names a step `<module>.<Class>.<method>`, so it differs from `am`'s; it does not depend on the service
   instances (`S::test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances`), and no recording stores
   a workflow digest. None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `LAUNCHER_TIMEOUT`, `AGENT_TIMEOUT_FLOOR`, `agent_timeout` (`workflow/task.py`) | `unlit/modules/workflow/application/logic/agent_timeout.py` |
| `TASK` (`workflow/task.py`) | `DeclaredWorkflowsService.task` in `unlit/modules/workflow/application/services/declared_workflows_service.py` |
| `INTEGRATE` (`workflow/integrate.py`) | `DeclaredWorkflowsService.integrate`, same file |
| the role loading of `am`'s `Workflow.validate` | `DeclaredWorkflowsService.check`, same file |

## Tests

`S` is `tests/modules/workflow/application/services/test_declared_workflows_service.py`; `L` is
`tests/modules/workflow/application/logic/test_agent_timeout.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_both_validate:29` | moved | `S::test_both_workflows_pass_the_check` | `check` loads the roles through `RoleFiles` and passes `INPUT_NAMES` and `LAUNCHER_TIMEOUT` |
| `test_launcher_timeout_is_the_dispatch_default:34` | reshaped | `L::test_the_launcher_timeout_is_dispatchs_default_timeout` and `L::test_the_launcher_timeout_is_thirty_minutes` | the constant is derived from `DEFAULT_TIMEOUT` and the thirty minutes are pinned (Finding 1) |
| `test_task_timeouts_are_the_chosen_values_floored_above_the_launcher:39` | reshaped | `S::test_the_task_agent_timeouts_are_the_chosen_values_floored_above_the_launcher` and `L::test_agent_timeout[twenty minutes is raised to the floor, thirty-five minutes is the floor itself, thirty-six minutes is above the floor and kept, ninety minutes is kept]` | the rule's assertions are a table of its own |
| `test_the_floor_is_the_launcher_timeout_plus_the_one_margin:55` | moved | `L::test_the_floor_is_the_launcher_timeout_plus_the_one_margin` | the source scan for `minutes=5` is not carried: the floor is `LAUNCHER_TIMEOUT + LAUNCHER_MARGIN` and the value is pinned |
| `test_integrate_timeout_is_floored_above_the_launcher:64` | moved | `S::test_the_integrate_agent_timeout_is_floored_above_the_launcher` | |
| `test_integrate_reuses_the_task_timeout_floor:69` | left | — | a source scan; one `agent_timeout` serves both workflows by construction |
| `test_declared_modules_never_import_pygents:77` | left | — | held by `xarch check --strict`: `application/services/` may import no library, and the profile's check `pygents-only-in-workflow` keeps `pygents` in `workflow/adapters/` |
| `test_each_validation_phase_names_its_own_critic:83` | moved | `S::test_each_validation_phase_names_its_own_critic` | |
| `test_task_critics_loop_back_once:88` | moved | `S::test_task_critics_loop_back_once` | |
| `test_integrate_declares_no_loop_and_no_feedback:104` | moved | `S::test_integrate_declares_no_loop_and_no_feedback` | |
| — | added | `S::test_a_role_that_does_not_load_is_refused[of two roles that do not load the one of the earlier phase is named]`, `S::test_a_held_bundle_error_is_the_refusals_cause_itself` and `S::test_each_distinct_role_is_loaded_once_in_declared_order` | the role half of `am`'s `validate`, now `check`'s; a missing or broken shipped bundle: `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_unknown_role_raises_naming_the_role`, `tests/modules/workflow/adapters/test_packaged_role_files.py::test_an_empty_system_file_raises` and `tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained` |
| — | added | `S::test_the_real_resolver_table_is_checked[an input the resolver table does not hold is refused naming the phase, merge_tip which only the real resolver table holds passes]` | `merge_tip` is outside `test_phases.py`'s stand-in set |
| — | added | `S::test_a_timeout_at_the_launcher_timeout_is_refused[a timeout equal to the launcher timeout is refused, a timeout one second above the launcher timeout passes]` | `check` passes `LAUNCHER_TIMEOUT` |
| — | added | `S::test_the_declared_roles_are_the_eight_shipped_roles` | one half of Finding 2 |
| — | added | `S::test_two_builds_are_equal_and_the_digest_does_not_depend_on_the_instances` | Finding 3 |
