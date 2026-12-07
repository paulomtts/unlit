# Test map: `am` `tests/test_errors.py`

Source: `am` at `74cc2a0`, `tests/test_errors.py`, which tests `src/agent_manager/errors.py`. This map also covers
`src/agent_manager/runtime/errors.py`, which has no test file of its own in `am`. Card `2ce44800`.

## Findings

None. The five `am` classes that `am` never tested (`AgentPhaseFailed`, `LimitWaitInterrupted`, `EngineError`,
`StoryBlockedError` and `StoryNotFoundError`) are now proved by the new tests named in the table below.

## Where each class went

No `unlit/kernel/errors.py` was made. `am` has no base exception: each of its six classes subclasses `RuntimeError` or
`ValueError` directly. Writing one would add code `am` does not have, and a base nothing raises would be a file no
behaviour reaches.

| `am` class | `unlit` place | proved by |
|---|---|---|
| `errors.py`: `AgentPhaseFailed` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_agent_phase_failure_carries_its_coordinates` (added) |
| `errors.py`: `LimitWaitInterrupted` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_interrupted_limit_wait_names_its_phase` (added) |
| `runtime/errors.py`: `EngineError` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_message_names_the_coordinates_it_has` and `::test_an_engine_error_keeps_its_reason_and_coordinates` (added) |
| `errors.py`: `StoryNotFoundError` | `unlit/modules/runs/domain/errors.py` | `tests/modules/runs/domain/test_errors.py::test_a_story_not_found_is_a_value_error_with_its_message` (added) |
| `errors.py`: `StoryBlockedError` | `unlit/modules/runs/domain/errors.py` | `tests/modules/runs/domain/test_errors.py::test_a_blocked_story_names_each_blocker_and_keeps_their_ids` (added) |
| `errors.py`: `IsolationUnavailableError` | `unlit/modules/harness/domain/errors.py` | `tests/modules/harness/domain/test_errors.py::test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out` (moved) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out:13` | moved | `tests/modules/harness/domain/test_errors.py::test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out` | also asserts the full message, to pin it byte for byte |
| `test_isolation_unavailable_is_an_envelope_and_exit_3_not_a_traceback:25` | reshaped | `tests/modules/runs/application/test_settle.py::test_settle`, `tests/cli/commands/test_run.py::test_a_settle_refusal_is_an_envelope_at_exit_3_and_run_is_not_called` | row `isolation-unavailable`: the refusal is a `SettleRefused`; row `isolation`: its envelope at exit 3. `am` asserted membership in `cli.HANDLED` |
| `test_errors_imports_nothing_from_the_package:30` | left | — | its rule, that the errors sit below every layer, is now `xarch check --strict`'s: a `domain/` may import only its own `domain/` and `kernel/`, and the guard test `tests/architecture/test_rules.py` runs that check |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_agent_phase_failure_carries_its_coordinates` | |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_interrupted_limit_wait_names_its_phase` | |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_message_names_the_coordinates_it_has[reason only]` | and the rows `phase only`, `function only`, `parameter only`, `phase and parameter`, `all three` |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_keeps_its_reason_and_coordinates` | |
| — | added | `tests/modules/runs/domain/test_errors.py::test_a_blocked_story_names_each_blocker_and_keeps_their_ids[one blocker]` | and the row `two blockers in order` |
| — | added | `tests/modules/runs/domain/test_errors.py::test_a_story_not_found_is_a_value_error_with_its_message` | |
