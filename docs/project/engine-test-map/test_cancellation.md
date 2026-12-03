# Test map: `am` `tests/runtime/test_cancellation.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_cancellation.py`, which tests the engine's cancel path
(`src/agent_manager/runtime/engine.py`, through `run_subtask_async`, the store and real `pygents` agents). Card
`da7f6748` maps the whole file; every row is `left` to the card that brings the engine's loop.

## Findings

1. A cancelled subtask leaves a resumable turn, and a resumed run cancelled again resumes from its own turn: no
   `unlit` test proves it yet. Closed by card `6215a331` (03.4.6.8).
2. An agent built or rebuilt by the engine carries no instance hooks (the checkpoint hooks are class-level). Closed by
   card `6215a331` (03.4.6.8).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/bridge.py` (the bridge part of the cancel path) | `ThreadBridge` in `unlit/modules/workflow/adapters/thread_bridge.py` ([test_bridge.md](test_bridge.md)) |
| `runtime/engine.py`: `run_subtask_async`, `_run` (the rest of the cancel path) | not built yet (card 03.4.6.8) |

## Tests

`H` is `tests/modules/workflow/adapters/test_harness_launcher.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` | left | — | card 03.4.6.8; the kill half is proved at the bridge level by `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`, the resumable turn is the engine's |
| `test_cancelling_mid_step_phase_leaves_a_resumable_turn:303` | left | — | card 03.4.6.8 |
| `test_a_resumed_run_cancelled_again_resumes_from_its_own_turn:330` | left | — | card 03.4.6.8 |
| `test_a_cancel_unregisters_the_agent_from_the_stop_signal:377` | left | — | card 03.4.6.8 |
| `test_cancelling_one_subtask_leaves_a_concurrent_one_running:399` | left | — | card 03.4.6.8 |
| `test_a_fresh_engine_built_agent_has_no_instance_hooks:469` | left | — | card 03.4.6.8 |
| `test_an_agent_rebuilt_on_resume_has_no_instance_hooks:482` | left | — | card 03.4.6.8 |
