# Test map: `am` `tests/runtime/test_engine_registry.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_engine_registry.py`, which tests freeing agent names in
`src/agent_manager/runtime/engine.py` and scans `src/agent_manager` for private registry access. Card `5334e07d`.

## Findings

None: every row is proved.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `PRIVATE_REGISTRY_ACCESS` | `tests/architecture/test_no_private_registry_access.py` |
| `run_subtask`, `_forget` | `PygentsEngine.walk`, `PygentsEngine.forget` (`unlit/modules/workflow/adapters/pygents_engine.py`), reached through `WorkflowController.walk_subtask` |

## Tests

`G` is `tests/architecture/test_no_private_registry_access.py`; `T` is `tests/modules/workflow/adapters/test_pygents_engine.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_finished_run_frees_its_agent_name:76` | reshaped | `T::test_a_finished_run_frees_its_agent_name` | walked by `PygentsEngine.walk`, not `run_subtask` |
| `test_an_escalated_run_frees_its_agent_name:89` | reshaped | `T::test_an_escalated_run_frees_its_agent_name` | walked by `PygentsEngine.walk`, not `run_subtask` |
| `test_cleanup_of_an_agent_that_was_never_registered_does_not_raise:98` | moved | `T::test_forget_of_a_name_never_registered_does_not_raise` | |
| `test_forget_frees_a_registered_name:108` | moved | `T::test_forget_frees_a_registered_name` | |
| `test_forget_lets_other_errors_through:117` | moved | `T::test_forget_lets_other_errors_through` | |
| `test_no_private_registry_access_in_src:131` | reshaped | `G::test_no_private_registry_access_in_src` | scans `unlit/`, not `src/agent_manager`; asserts the scan found files |

## Added

- `G::test_the_pattern_flags_only_private_attributes`: the pattern flags a private attribute of each registry and
  leaves the public `get` and `unregister` alone.
