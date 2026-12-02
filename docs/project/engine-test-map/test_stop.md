# Test map: `am` `tests/runtime/test_stop.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_stop.py`. Card `2ce44800`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/stop.py`: `Command`, `StopSignal` | `unlit/kernel/stop.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_first_trigger_is_primary:20` | moved | `tests/kernel/test_stop.py::test_first_trigger_is_primary` | |
| `test_trigger_pauses_registered_agents_and_late_registrations:26` | moved | `tests/kernel/test_stop.py::test_trigger_pauses_registered_agents_and_late_registrations` | |
| `test_unregistered_agents_are_not_paused:34` | moved | `tests/kernel/test_stop.py::test_unregistered_agents_are_not_paused` | |
| `test_request_pauses_registered_agents_and_leaves_primary_unset:42` | moved | `tests/kernel/test_stop.py::test_request_pauses_registered_agents_and_leaves_primary_unset` | |
| `test_request_returns_whether_requested_changed:52` | moved | `tests/kernel/test_stop.py::test_request_returns_whether_requested_changed` | |
| `test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop:62` | moved | `tests/kernel/test_stop.py::test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop` | |
| `test_agent_registered_after_request_is_paused_at_once:74` | moved | `tests/kernel/test_stop.py::test_agent_registered_after_request_is_paused_at_once` | |
| `test_first_trigger_after_a_request_becomes_primary:81` | moved | `tests/kernel/test_stop.py::test_first_trigger_after_a_request_becomes_primary` | |
| `test_an_unknown_command_is_refused_before_any_effect:88` | moved | `tests/kernel/test_stop.py::test_an_unknown_command_is_refused_before_any_effect` | |
| — | added | `tests/kernel/test_stop.py::test_unregistering_an_agent_never_registered_is_a_no_op` | `am` states it in a docstring and tests it nowhere |
| — | added | `tests/kernel/test_stop.py::test_an_agent_registered_twice_is_paused_once_per_stop` | the set semantics `am` relies on, untested there |
