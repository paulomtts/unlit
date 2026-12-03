# Test map: `am` `tests/runtime/test_engine_registry.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_engine_registry.py`, which tests freeing agent names in
`src/agent_manager/runtime/engine.py` and scans `src/agent_manager` for private registry access. Card `5334e07d`.

## Findings

1. Freeing an agent's name on every exit of a run (done, escalated, never registered) is not proved: there is no engine
   yet. Closed by card `e12a99f9` (03.4.6.7).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `PRIVATE_REGISTRY_ACCESS` | `tests/architecture/test_no_private_registry_access.py` |
| `run_subtask`, `_forget` | not yet brought over: card 03.4.6.7 (`e12a99f9`) |

## Tests

`G` is `tests/architecture/test_no_private_registry_access.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_finished_run_frees_its_agent_name:76` | `left` | — | run_subtask and _forget are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_an_escalated_run_frees_its_agent_name:89` | `left` | — | run_subtask and _forget are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_cleanup_of_an_agent_that_was_never_registered_does_not_raise:98` | `left` | — | run_subtask and _forget are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_forget_frees_a_registered_name:108` | `left` | — | run_subtask and _forget are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_forget_lets_other_errors_through:117` | `left` | — | run_subtask and _forget are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_no_private_registry_access_in_src:131` | reshaped | `G::test_no_private_registry_access_in_src` | scans `unlit/`, not `src/agent_manager`; asserts the scan found files |

## Added

- `G::test_the_pattern_flags_only_private_attributes`: the pattern flags a private attribute of each registry and
  leaves the public `get` and `unregister` alone.
