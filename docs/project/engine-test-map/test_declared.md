# Test map: `am` `tests/workflow/test_declared.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_declared.py`, which tests `src/agent_manager/workflow/task.py` and
`src/agent_manager/workflow/integrate.py`. Card `a7d41c09`.

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/task.py` and `workflow/integrate.py` are left for milestone 4.

## Tests

Every row is `left`: it imports both declared workflows, which land in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_both_validate:29` | left | — | milestone 4 |
| `test_launcher_timeout_is_the_dispatch_default:34` | left | — | milestone 4 |
| `test_task_timeouts_are_the_chosen_values_floored_above_the_launcher:39` | left | — | milestone 4 |
| `test_the_floor_is_the_launcher_timeout_plus_the_one_margin:55` | left | — | milestone 4; the margin's value alone is proved now by `tests/modules/workflow/domain/test_phases.py::test_the_launcher_margin_is_five_minutes` |
| `test_integrate_timeout_is_floored_above_the_launcher:64` | left | — | milestone 4 |
| `test_integrate_reuses_the_task_timeout_floor:69` | left | — | milestone 4 |
| `test_declared_modules_never_import_pygents:77` | left | — | milestone 4 |
| `test_each_validation_phase_names_its_own_critic:83` | left | — | milestone 4 |
| `test_task_critics_loop_back_once:88` | left | — | milestone 4 |
| `test_integrate_declares_no_loop_and_no_feedback:104` | left | — | milestone 4 |
