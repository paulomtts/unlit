# Test map: `am` `tests/test_dispatch.py`

Source: `am` at `74cc2a0`, `tests/test_dispatch.py`, which tests `src/agent_manager/dispatch.py`: `next_attempt`,
`resolve_target`, `build_dispatch`, `classify`, `read_result`, `_append_feedback`, `_broken_gate_message`, the runner of
an agent phase (`AgentRunner`), its usage-limit waits and `adopt`. Card `d0d50a8e` maps the whole file and brings lines
1-380 of `dispatch.py`; card `bc8bb7ca` brings the runner, and card `cc440b98` its usage-limit waits and `adopt`. The
rows still `left` say why.

No seam case exists for this card: the launcher's `steps.json` has no `dispatch`, `classify` or `resolve_target` call,
so there is no `steps_seam_*.md` for it.

## Findings

1. **The harness names and the default harness are given to `resolve_target`** by the runner, which asks its
   launcher (`AgentLauncher.harnesses`); `HarnessLauncher` reads them from `harness`'s `ListHarnesses`. Proved by
   `tests/modules/harness/application/test_list_harnesses.py` and
   `R::test_the_harness_names_come_from_the_launcher`. None, by design.
2. **The runner is given the run folder** (`RunnerSettings.run_folder`) and opens its attempts in
   `run_folder / card_id`; `WalkService` hands it `WalkSubtask.run.folder`, and that this is the folder `runstore`'s
   `OpenRunFolder` answers is the composition root's. Milestone 5.
3. **`classify` takes the limit hit already read** by the `harness` module (`Launched.limit`), so `am`'s `clock` and
   `adapter.limit_hit` parameters are gone; the reading is proved by
   `tests/modules/harness/application/services/test_launch_service.py`. None, by design.
4. **`ProcessEnd` carries no log path**, so `classify` cannot read the log as a result: `am`'s "stdout is never the
   channel" holds by construction as well as by the row `a good log does not rescue a bad result file`. None, by
   design.
5. **`next_attempt` counts attempt folders only**, a deviation recorded in `docs/project/engine-deviations.md`. None,
   by design.
6. **`adopt` reads another run through the `RecordedRuns` port.** Its adapter is `RunstoreRecordedRuns`, over
   `runstore`'s `ReadRecordedRun`: the run's events replayed (never the run tables), a run with no events or events that
   cannot be read answered as `RecordedRunUnreadable` with a `"<class>: <text>"` reason, and retired usage keys shed by
   the replay. The walk tests still fold the port from the earlier walks' journal writes, so the rows above prove the
   links one by one. Closed by card `67fd98f3`.
7. **The journal port has no adapter** (`PhaseJournal`): `RunstoreJournal` implements `StepJournal` and
   `CheckpointJournal` (`record_phase`, `record_subtask`, `save_checkpoint`) but not `record_attempt`, and the walk
   tests hand the runner a mock with the port's spec. Milestone 5.
8. **A running attempt cannot be cancelled yet**: `HarnessLauncher` makes a fresh `LaunchHandle` per launch, and nothing
   outside the adapter reaches it. Closed by card `da7f6748` (03.4.6.2).
9. **`adopt` had no caller in `am`**: nothing in `am` at `74cc2a0` calls `AgentRunner.adopt`. In `unlit` the agent
   tool of `WorkflowCompiler` calls it when a resume carries a floor, and
   `tests/modules/workflow/application/test_walk_exactly_once.py::test_a_crash_after_the_dispatch_returned_adopts_on_resume`
   proves a finished phase is adopted once across a crash. Closed by card `5334e07d`, with card `6215a331`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `RESULT_NAME`, `DEFAULT_TIMEOUT`, `Target` (the harness by name, Finding 1), `Verdict` | `unlit/modules/workflow/domain/dispatch.py` |
| `models.Dispatch`, `models.HarnessAssignment`, `models.AttemptStatus` (its four outcomes, as `VerdictStatus`) | `unlit/modules/workflow/domain/dispatch.py`, `workflow`'s own |
| the JSON and model half of `read_result` | `Verdict.of_result_text` in `unlit/modules/workflow/domain/dispatch.py` |
| new: `ProcessEnd`, `ResultModel` | `unlit/modules/workflow/domain/dispatch.py` |
| `resolve_target`, `build_dispatch`, the exit half of `classify` (`exit_verdict`), `_append_feedback` (`append_feedback`), `_broken_gate_message` (`broken_gate_message`) | `unlit/modules/workflow/application/logic/dispatch.py` |
| `next_attempt`, `read_result`, `classify`, `prompt.RenderedPrompt.write` (`write_prompt`) | `AttemptService` in `unlit/modules/workflow/application/services/attempt_service.py` |
| new: `DispatchFiles`, `LocalDispatchFiles`, `FakeDispatchFiles` | `unlit/modules/workflow/application/ports/dispatch_files.py`, `unlit/modules/workflow/adapters/local_dispatch_files.py`, `tests/fakes/fake_dispatch_files.py` |
| `FEEDBACK_HEADING` (the re-export) | not re-exported: `append_feedback` imports it from `unlit/modules/workflow/application/logic/brief.py` |
| `STDOUT_NAME`; new: `HarnessNames`, `RunnerSettings` | `unlit/modules/workflow/domain/dispatch.py` |
| `AgentRunner` (`__call__` is `run`, `_attempt`, `_worktree`, `_record_phase`, `_record_attempt`) | `AgentRunnerService` in `unlit/modules/workflow/application/services/agent_runner.py` (the profile names every service class `*Service`) |
| `AgentRunner.timeout_for` | `timeout_for` in `unlit/modules/workflow/application/logic/dispatch.py` |
| `AgentRunner.turn_allowance` | `turn_allowance` in `unlit/modules/workflow/application/logic/limit_wait.py` (set by `WalkService`) |
| `_spawn_kwargs` | not brought (deviation "A launch carries a handle, not an `on_spawn` hook") |
| `walk.bind_arguments`, `walk.gate_values` | `unlit/modules/workflow/application/logic/binding.py` |
| `walk.GateVerdict`, `walk.RESERVED_CONTEXT_KEYS` | `unlit/modules/workflow/domain/gate_verdict.py` |
| `walk.evaluate_gates` | `GateEvaluationService.evaluate` in `unlit/modules/workflow/application/services/gate_evaluation.py` |
| `models.PhaseRun`, `models.Attempt` as the runner records them | `PhaseRecord`, `AttemptRecord` in `unlit/modules/workflow/domain/journal.py` |
| `store.record_phase`, `store.record_attempt` | the `PhaseJournal` port, `unlit/modules/workflow/application/ports/phase_journal.py` (Finding 7) |
| the launcher callable, `target.adapter.build_command` | the `AgentLauncher` port, `HarnessLauncher` over `harness`'s `BuildCommand` and `Launch`, `FakeAgentLauncher` |
| the launcher's own exceptions | `LaunchFailed` in `unlit/modules/workflow/domain/errors.py` |
| `store_db.StoreBusyError` as the runner sees it | `JournalBusy` in `unlit/modules/workflow/domain/errors.py` |
| `Adopted`, `MAX_LIMIT_WAITS`, `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`, `UNKNOWN_RESET_RETRIES`, `LIMIT_POLL` | `unlit/modules/workflow/domain/dispatch.py` |
| the runner's `max_limit_wait_hours`, `limit_margin`, `unknown_reset_backoff`, `poll_interval` | fields of `RunnerSettings` in `unlit/modules/workflow/domain/dispatch.py` |
| `_recorded_phase` | `recorded_phase` in `unlit/modules/workflow/application/logic/adoption.py`, over the `RecordedRuns` port (Finding 6) |
| `_limit_deadline` | `limit_deadline` in `unlit/modules/workflow/application/logic/limit_wait.py` |
| `sleeper` | the `Sleeper` port, `unlit/modules/workflow/application/ports/sleeper.py` (`SystemSleeper`, `FakeSleeper`) |
| `stop_requested` | the `StopCheck` port, `unlit/modules/workflow/application/ports/stop_check.py` (`StopSignal.stop_requested`; a stop during a usage-limit wait end to end: `tests/modules/workflow/application/test_walk_task.py::test_walk_task_stops`) |
| `_wait_out`, `_stopped`, `adopt`, `_decline` | `AgentRunnerService` in `unlit/modules/workflow/application/services/agent_runner.py` |
| `Clock`, `_utcnow` | `kernel/time.py` `Clock`, injected |
| `store.replay_events` (as `adopt` uses it) | `RecordedRuns.read`, `unlit/modules/workflow/application/ports/recorded_runs.py` (Finding 6) |
| `JournalError`, `ValidationError` (as `adopt` catches them) | `RecordedRunUnreadable` in `unlit/modules/workflow/domain/errors.py` |
| new: `RecordedPhase`, `RecordedSubtask`, `RecordedRun` | `unlit/modules/workflow/domain/journal.py` |

## Tests

`D` is `tests/modules/workflow/domain/test_dispatch.py`, `L` `tests/modules/workflow/application/logic/test_dispatch.py`,
`S` `tests/modules/workflow/application/services/test_attempt_service.py`, `R`
`tests/modules/workflow/application/services/test_agent_runner.py`, `G`
`tests/modules/workflow/application/services/test_gate_evaluation.py`, `A`
`tests/modules/workflow/adapters/test_harness_launcher.py`, `W` `tests/modules/workflow/application/logic/test_limit_wait.py`,
`P` `tests/modules/workflow/application/logic/test_adoption.py`. 122 rows are mapped and 16 are `left`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_first_attempt_is_numbered_one:60` | reshaped | `S::test_next_attempt[the first attempt is numbered one]` | over `FakeDispatchFiles` |
| `test_an_existing_attempt_directory_is_never_reused:64` | reshaped | `S::test_next_attempt[existing attempts are never reused]` | |
| `test_attempt_numbers_are_per_phase:73` | reshaped | `S::test_next_attempt[numbers are per phase]` | |
| `test_next_attempt_is_one_past_paths_highest_attempt:79` | reshaped | `S::test_next_attempt[one attempt existing is two, three attempts existing is four]` | it monkeypatched a private seam; the count itself is proved |
| `test_next_attempt_equals_highest_attempt_plus_one_on_disk[3]:93` | reshaped | `S::test_next_attempt[the first attempt is numbered one, one attempt existing is two, three attempts existing is four]` | a plain file and a gap are rows of their own (Finding 5) |
| `test_the_attempt_directory_is_outside_the_worktree:101` | reshaped | `R::test_run_returns[a valid result with passing gates is the phase result]`, `S::test_open_attempt` | the folder is `<run folder>/<card>/<phase>.<n>`, never under the worktree; that the run folder is `runstore`'s is Finding 2 |
| `test_a_written_prompt_lands_in_the_attempt_directory:113` | reshaped | `S::test_write_prompt[the prompt lands in the attempt folder as utf-8]` | `RenderedPrompt.write` is `AttemptService.write_prompt` |
| `test_an_explicit_harness_assignment_wins:204` | reshaped | `L::test_resolve_target[an explicit harness assignment wins]` | the harness is named, not held (Finding 1) |
| `test_an_unassigned_role_falls_back_to_the_default_harness_and_its_policy_model:219` | reshaped | `L::test_resolve_target[an unassigned role falls back to the default harness and its policy model]` | |
| `test_a_harness_with_no_adapter_is_a_named_engine_error:229` | reshaped | `L::test_resolve_target_refuses[a harness with no adapter is a named engine error, no adapters at all lists none]` | the whole reason |
| `test_a_role_with_no_default_model_for_the_harness_is_a_named_engine_error:244` | reshaped | `L::test_resolve_target_refuses[a role with no default model for the harness is a named engine error]` | the whole reason |
| `test_a_dispatch_points_at_the_attempt_directorys_result_file:323` | reshaped | `L::test_build_dispatch_points_at_the_attempt_folders_result_file` | the whole record compared |
| `test_a_valid_result_file_classifies_ok:348` | reshaped | `S::test_classify[a valid result after a clean exit is ok]` | |
| `test_a_result_that_fails_the_model_classifies_schema_invalid:358` | reshaped | `S::test_read_result[json the model refuses is schema invalid]`, `D::test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text` | |
| `test_a_non_json_result_classifies_schema_invalid:368` | reshaped | `S::test_read_result[text that is not json is schema invalid]`, `D::test_of_result_text[text that is not json is schema_invalid]` | the whole detail |
| `test_a_result_file_that_is_not_utf8_classifies_schema_invalid:378` | reshaped | `S::test_read_result[bytes that are not utf-8 are schema invalid]` | the whole detail |
| `test_a_result_less_phase_is_ok_with_no_result_at_all:389` | reshaped | `S::test_classify[a result-less phase is ok with no result at all]` | the whole `Verdict`, so `detail` and `fatal` too |
| `test_a_result_less_phase_judges_a_bad_exit_on_status_alone[2]:401` | reshaped | `S::test_classify[a result-less phase judges a timeout on status alone, a result-less phase judges exit 2 on status alone]` | |
| `test_a_result_less_phase_never_reads_a_result_file_that_is_there:413` | reshaped | `S::test_classify[a result-less phase never reads a result file that is there]` | the fake records no call |
| `test_a_result_less_phase_with_no_file_on_disk_is_still_ok:423` | reshaped | `S::test_classify[a result-less phase with no file is ok]` | |
| `test_a_missing_result_file_after_exit_zero_classifies_harness_error:430` | reshaped | `S::test_classify[a missing result after exit zero is a harness error]` | |
| `test_a_non_zero_exit_classifies_harness_error:437` | reshaped | `S::test_classify[a non-zero exit never reads the result]` | |
| `test_a_timeout_classifies_harness_error_and_never_reads_the_result:447` | reshaped | `S::test_classify[a timeout never reads the result]`, `L::test_exit_verdict[a timeout is a harness error marked timed out]` | the fake records no call |
| `test_a_non_zero_exit_classifies_harness_error_not_timed_out:460` | reshaped | `S::test_classify[a non-zero exit never reads the result]`, `L::test_exit_verdict[a non-zero exit is a harness error not timed out]` | |
| `test_stdout_is_never_the_channel:470` | reshaped | `S::test_classify[a good log does not rescue a bad result file]` | Finding 4 |
| `test_read_result_with_no_model_is_ok_without_touching_the_path:483` | reshaped | `S::test_read_result[no model is ok without touching the path, no model and no path is ok]` | the fake records no call |
| `test_read_result_judges_the_file_alone:487` | reshaped | `S::test_read_result[a missing file is a harness error, text that is not json is schema invalid, json the model refuses is schema invalid, bytes that are not utf-8 are schema invalid, a valid file is ok with its dump]` | one row per case |
| `test_classify_after_a_clean_exit_is_read_result:509` | reshaped | `S::test_classify_after_a_clean_exit_is_read_result` | |
| `test_a_valid_result_with_passing_gates_is_the_phase_result:613` | reshaped | `R::test_run_returns[a valid result with passing gates is the phase result]`, `R::test_the_phase_records[a done phase is started then done]` | |
| `test_the_injected_launcher_is_the_only_way_a_process_could_start:631` | reshaped | `R::test_the_launcher_gets_the_attempts_dispatch`, `A::test_launch` | no `Popen` trap: the service imports no process code, and the argv is the harness's (`BuildCommand`) |
| `test_the_outcome_is_journalled_on_the_attempt:664` | reshaped | `R::test_the_terminal_attempt_record[a clean exit]` | the whole record; `AttemptRecord` has no usage fields |
| `test_the_engine_never_opens_the_harness_log[3]:703` | reshaped | `R::test_the_runner_never_opens_the_log[after a clean exit, after a non-zero exit, after a timeout]` | no file call names `stdout.log`; the log's state is the launcher's |
| `test_a_timed_out_attempt_journals_its_duration_and_no_usage:748` | reshaped | `R::test_the_terminal_attempt_record[a timeout]` | |
| `test_a_persistently_invalid_result_retries_to_max_attempts_then_fails:767` | reshaped | `R::test_run_fails[a persistently invalid result retries to max attempts then fails]`, `R::test_feedback_through_the_runner[a retry carries the feedback after exactly one contract]` | |
| `test_a_non_json_result_is_schema_invalid_and_retried:793` | reshaped | `R::test_run_returns[a non-json result is schema invalid and retried]` | |
| `test_two_harness_errors_fail_the_phase_as_today:808` | reshaped | `R::test_the_redispatch[two harness errors fail the phase]` | |
| `test_a_non_zero_exit_is_harness_error:838` | reshaped | `R::test_run_fails[a non-zero exit is a harness error]` | the whole detail |
| `test_a_timeout_is_harness_error_and_the_log_survives:851` | reshaped | `R::test_run_fails[a timeout is a harness error]`, `R::test_the_runner_never_opens_the_log[after a timeout]` | the log stays where the launcher left it |
| `test_a_harness_error_is_redispatched_once_and_the_second_attempt_can_succeed:876` | reshaped | `R::test_the_redispatch[a harness error is redispatched once and the second attempt can succeed]` | |
| `test_an_ok_first_attempt_dispatches_once:894` | reshaped | `R::test_the_redispatch[an ok first attempt dispatches once]` | |
| `test_a_redispatch_brief_carries_no_harness_error_feedback:906` | reshaped | `R::test_the_redispatch_brief_carries_no_feedback` | |
| `test_the_redispatch_warning_names_the_journalled_attempt_number:922` | reshaped | `R::test_the_redispatch[the warning names the recorded attempt number]` | |
| `test_a_redispatch_does_not_consume_the_retry_budget:941` | reshaped | `R::test_the_redispatch[a redispatch does not spend the budget]` | |
| `test_a_redispatch_plus_a_spent_retry_budget_stops_at_budget_plus_one:957` | reshaped | `R::test_the_redispatch[a redispatch plus a spent budget stops at budget plus one]` | |
| `test_a_harness_error_after_a_schema_retry_is_still_redispatched:975` | reshaped | `R::test_the_redispatch[a harness error after a schema retry is still redispatched]`, `R::test_feedback_through_the_runner[a redispatch after a schema retry keeps the one feedback block]` | |
| `test_a_second_harness_error_after_a_schema_retry_fails_the_phase:997` | reshaped | `R::test_the_redispatch[a second harness error after a schema retry fails the phase]` | |
| `test_a_phase_with_no_retry_block_still_gets_the_redispatch:1017` | reshaped | `R::test_the_redispatch[a phase with no retry block still gets the redispatch]` | |
| `test_a_broken_gate_on_the_redispatch_fails_at_once:1032` | reshaped | `R::test_the_redispatch[a broken gate on the redispatch fails at once]` | |
| `test_a_non_zero_exit_is_redispatched:1049` | reshaped | `R::test_the_redispatch[a non-zero exit is redispatched]` | |
| `test_a_timeout_is_never_redispatched:1061` | reshaped | `R::test_the_redispatch[a timeout is never redispatched]` | |
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | reshaped | `L::test_timeout_for[the phase override wins, the run default is next, neither is 1800, only another phase's override is 1800, an override for another phase is not read, a sub-floor override passes through, a sub-floor run default passes through, an override beats the declared limit, the declared limit beats the run default, the declared limit beats 1800, another phase's override does not beat it]` | a pure rule; `unlit` puts a step's declared limit between the phase override and the run default (engine-deviations.md, "A step's time limit is the launcher's") |
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | reshaped | `L::test_timeout_for[neither is 1800]`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]` | the default; the recording holds each dispatch's timeout, 1800, through the real wiring |
| `test_runners_do_not_share_one_overrides_table:1185` | left | — | `RunnerSettings` is frozen and built per runner, so no table is shared (`D::test_the_runner_settings_cannot_be_changed`) |
| `test_each_attempt_journals_the_timeout_resolved_for_its_phase:1202` | reshaped | `R::test_timeouts[each attempt records the timeout resolved for its phase]` | |
| `test_the_launcher_receives_the_resolved_timeout:1226` | reshaped | `R::test_timeouts[each attempt records the timeout resolved for its phase]`, `A::test_launch` | the dispatch carries the timeout; the adapter hands it to `Launch` |
| `test_a_redispatch_keeps_the_phase_timeout:1246` | reshaped | `R::test_timeouts[a redispatch keeps the phase timeout]` | |
| `test_a_timed_out_attempt_under_an_override_is_dispatched_once_with_it:1265` | reshaped | `R::test_timeouts[a timed-out attempt under an override is dispatched once with it]` | |
| `test_timeout_is_not_a_runner_field:1288` | left | — | an unknown keyword is Python's refusal; nothing of `unlit`'s own |
| `test_a_result_less_phase_redispatches_a_bad_exit:1302` | reshaped | `R::test_the_redispatch[a result-less phase redispatches a bad exit]` | |
| `test_a_launcher_exception_is_not_redispatched:1324` | reshaped | `R::test_run_raises[a launcher raising LaunchFailed, a launcher raising OSError]` | a launch that cannot start is `LaunchFailed` (deviation "A launch that cannot start is `LaunchFailed`") |
| `test_a_retryable_gate_failure_re_dispatches_with_the_gate_detail:1344` | reshaped | `R::test_gates_through_the_runner[a retryable gate failure is retried]`, `R::test_a_retryable_gate_failure_feeds_its_message_back` | |
| `test_a_gate_failure_outside_retry_on_is_not_retried:1369` | reshaped | `R::test_run_fails[a gate failure outside retry on is dispatched once]` | |
| `test_a_gate_failure_keeps_the_dispatch_s_own_result:1385` | reshaped | `R::test_a_gate_failure_keeps_the_dispatchs_own_result` | |
| `test_a_gate_that_raises_stops_after_one_dispatch:1403` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch]` | |
| `test_agent_runner_maps_a_broken_gate_to_a_fatal_gate_failed[3]:1479` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch, a str gate stops after one dispatch, an empty-list gate stops after one dispatch]` | the whole detail, recorded as the phase's |
| `test_a_warning_gate_passes_and_warns_exactly_once:1499` | reshaped | `R::test_gates_through_the_runner[a warning gate passes and warns once]` | |
| `test_a_failing_gate_records_the_rendered_message_as_the_detail:1517` | reshaped | `R::test_gates_through_the_runner[a failing gate records the rendered message as the phase detail]`, `R::test_a_retryable_gate_failure_feeds_its_message_back` | |
| `test_an_unbindable_gate_parameter_propagates_as_engine_error:1543` | reshaped | `R::test_an_unbindable_gate_propagates_and_fails_the_phase`, `G::test_an_unbindable_gate_propagates` | the whole detail |
| `test_a_warning_before_a_failing_gate_is_kept_once:1567` | reshaped | `R::test_gates_through_the_runner[a warning before a failing gate is kept once]` | |
| `test_a_result_less_phase_still_runs_its_gates_against_none:1585` | reshaped | `R::test_gates_through_the_runner[a result-less phase runs its gates against None]` | |
| `test_a_control_flow_signal_from_a_gate_is_not_caught:1608` | reshaped | `R::test_a_control_flow_signal_from_a_gate_propagates_unrecorded`, `G::test_a_control_flow_signal_is_not_caught` | |
| `test_agent_runner_takes_a_failing_verdict_from_the_shared_evaluator:1622` | reshaped | `R::test_gates_through_the_runner[a failing gate records the rendered message as the phase detail]`, `G::test_evaluate_gates[a failing mapping fails with its sorted message]` | no monkeypatched evaluator: the real one is driven through a failing gate |
| `test_agent_runner_maps_a_broken_verdict_from_the_shared_evaluator_to_fatal:1651` | reshaped | `R::test_gates_through_the_runner[a raising gate stops after one dispatch]`, `G::test_evaluate_gates[a raising gate is broken]` | as `:1622` |
| `test_a_phase_with_no_retry_block_dispatches_exactly_once:1676` | reshaped | `R::test_run_fails[a phase with no retry block dispatches exactly once]` | |
| `test_a_phase_with_no_result_model_declared_needs_no_table_entry:1693` | reshaped | `R::test_run_returns[a result-less phase returns None]` | there is no table to need an entry in; the result path is `spec.1/result.json` |
| `test_a_spec_phase_validates_its_result_and_returns_the_json_dump:1742` | reshaped | `R::test_run_returns[a spec phase returns its json dump]`, `R::test_the_result_contract_embeds_the_result_schema[a spec phase's SpecResult]` | |
| `test_a_spec_result_missing_path_is_schema_invalid_and_fails_the_phase:1759` | reshaped | `R::test_run_fails[a spec result missing path is schema invalid]` | the whole detail |
| `test_a_spec_attempt_that_writes_no_result_file_is_a_harness_error:1776` | reshaped | `R::test_run_fails[a spec attempt with no result file is a harness error]` | redispatched once, then the second attempt's detail |
| `test_an_unregistered_result_model_is_a_named_engine_error:1790` | left | — | a phase's `result` is its class (`domain/phases.py`); there is no result-model table by name |
| `test_a_context_with_no_worktree_is_a_named_engine_error:1805` | reshaped | `R::test_run_refuses_before_recording[no worktree, a worktree of None]` | nothing recorded, nothing launched |
| `test_a_failed_attempt_row_write_leaves_neither_line_nor_row:1818` | reshaped | `R::test_run_raises[a failing record_attempt]` | that an event and its row are one transaction is `runstore`'s |
| `test_all_four_outcome_names_are_journalled_as_distinct_values:1842` | reshaped | `R::test_the_four_outcomes_are_recorded_as_themselves[ok, schema_invalid, gate_failed, harness_error]` | |
| `test_an_unexpected_error_mid_attempt_still_closes_the_phase:1879` | reshaped | `R::test_run_raises[a launcher raising OSError, a failing record_attempt]` | the whole detail; a launch that cannot start is `LaunchFailed`, and the refused attempt row is the unexpected error |
| `test_a_busy_record_propagates_without_a_failed_phase_record[2]:1903` | reshaped | `R::test_a_busy_journal_propagates_without_a_failed_record[from record_phase done, from record_attempt]` | `JournalBusy` is the port's busy error |
| `test_a_default_runner_carries_the_shipped_result_model_table:1943` | left | — | a phase's `result` is its class; there is no result-model table by name |
| `test_the_production_runner_factory_carries_the_shipped_table:1961` | left | — | a phase's `result` is its class; there is no result-model table by name |
| `test_the_prompt_the_launcher_is_pointed_at_is_the_full_brief:1992` | reshaped | `R::test_the_brief_holds_its_parts_in_order`, `R::test_the_brief[the prompt is the whole brief with its result contract]` | |
| `test_the_result_contract_embeds_the_phases_result_schema:2013` | reshaped | `R::test_the_result_contract_embeds_the_result_schema[an explore phase's CriticResult]` | |
| `test_a_phase_with_no_declared_result_gets_no_result_contract:2028` | reshaped | `R::test_the_brief[a result-less phase gets no result contract]` | |
| `test_the_journalled_prompt_path_is_the_file_the_launcher_was_pointed_at:2051` | reshaped | `R::test_the_recorded_prompt_path_is_the_launchers` | |
| `test_a_role_with_no_methodology_still_composes_a_brief:2083` | reshaped | `R::test_the_brief[a role with no methodology still composes]` | |
| `test_a_methodology_documents_own_headings_survive_into_the_brief:2099` | reshaped | `R::test_the_brief_holds_its_parts_in_order` | |
| `test_a_prompt_that_cannot_be_written_is_a_named_engine_error:2116` | reshaped | `R::test_run_raises[a prompt that cannot be written]` | nothing launched, phase `failed` with the whole detail |
| `test_a_retry_prompt_carries_the_feedback_after_exactly_one_contract:2142` | reshaped | `R::test_feedback_through_the_runner[a retry carries the feedback after exactly one contract]` | the whole prompt |
| `test_a_third_attempt_accumulates_both_feedback_blocks_with_one_contract:2162` | reshaped | `R::test_feedback_through_the_runner[a third attempt carries both blocks oldest first with one contract]` | the whole prompt |
| `test_each_attempts_prompt_names_its_own_result_path:2186` | reshaped | `R::test_feedback_through_the_runner[the first prompt carries no feedback and its own result path, a retry carries the feedback after exactly one contract]` | |
| `test_a_retry_changes_only_the_result_path_and_the_feedback:2204` | reshaped | `R::test_feedback_through_the_runner[the first prompt carries no feedback and its own result path, a retry carries the feedback after exactly one contract]` | both prompts compared whole |
| `test_accumulated_feedback_blocks_keep_the_order_they_were_produced:2226` | reshaped | `R::test_feedback_through_the_runner[a third attempt carries both blocks oldest first with one contract]` | |
| `test_result_class_is_used_directly:2254` | reshaped | `R::test_run_returns[a result class is used directly]` | |
| `test_a_result_class_wins_over_a_same_named_table_entry:2271` | left | — | there is no result-model table by name |
| `test_phase_model_retry_is_honoured:2294` | reshaped | `R::test_run_returns[a schema retry then ok]` | |
| `test_phase_model_retry_does_not_retry_an_outcome_outside_on:2313` | reshaped | `R::test_run_fails[a gate failure not in on with attempts left is dispatched once]` | |
| `test_a_launcher_that_declares_on_spawn_gets_the_bridge_calls_hook:2350` | left | — | no `on_spawn` hook and no signature inspection (deviation "A launch carries a handle, not an `on_spawn` hook"); cancelling a running attempt is the bridge's (Finding 8) |
| `test_a_launcher_that_declares_on_spawn_gets_none_outside_a_bridge_call:2366` | reshaped | `A::test_every_launch_gets_a_fresh_unkilled_handle` | outside a bridge call a launch's handle is fresh and never killed |
| `test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378` | left | — | no `on_spawn` hook (deviation "A launch carries a handle, not an `on_spawn` hook"); cancelling a running attempt is the bridge's (Finding 8) |
| `test_adopt_returns_the_recorded_result_without_dispatching:2494` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]` | the source run is the `RecordedRuns` port's answer |
| `test_adopted_is_a_frozen_plain_value:2508` | moved | `D::test_adopted_is_a_frozen_plain_value` |  |
| `test_an_attempt_at_or_below_the_floor_is_not_adopted:2516` | reshaped | `R::test_adopt[an attempt at or below the floor is not adopted]`, `P::test_adoptable_attempt` |  |
| `test_an_orphaned_attempt_is_never_adopted:2526` | reshaped | `R::test_adopt[an orphaned started attempt is never adopted, a harness_error attempt is never adopted]` | a valid file on disk does not rescue either |
| `test_a_result_that_no_longer_validates_is_declined[3]:2560` | reshaped | `R::test_adopt_declines[a deleted result declines, a result that is not JSON declines, a result the model refuses declines]` |  |
| `test_a_gate_that_fails_now_declines:2583` | reshaped | `R::test_adopt_declines[a gate that fails now declines]` |  |
| `test_a_gate_that_raises_now_declines_rather_than_raising:2596` | reshaped | `R::test_adopt_declines[a gate that raises now declines]` |  |
| `test_adopt_reads_the_journal_not_the_projection:2613` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_the_recorded_run_is_read_from_the_events_and_never_from_the_rows` | `RunstoreRecordedRuns` reads through `ReadRecordedRun`, which replays the events (Finding 6) |
| `test_adopt_reads_another_runs_journal:2624` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]` | the source is a port argument, nothing is copied (no attempt record) |
| `test_adopt_finds_the_card_under_any_story_of_the_source_run:2650` | reshaped | `R::test_adopt[the card under another story is adopted]`, `P::test_recorded_phase` |  |
| `test_a_phase_or_card_the_source_run_never_recorded_adopts_nothing_silently:2668` | reshaped | `R::test_adopt[a phase the source run never recorded adopts nothing, a card the source run never recorded adopts nothing]` |  |
| `test_the_highest_ok_attempt_above_the_floor_is_adopted:2688` | reshaped | `R::test_adopt[the highest ok attempt above floor 0, the highest ok attempt above floor 1, nothing above floor 2]` |  |
| `test_a_source_run_with_no_events_declines:2707` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_run_with_no_events_is_a_journal_error`, `tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[unreadable]`, `tests/modules/workflow/adapters/test_runstore_recorded_runs.py::test_an_unreadable_run_raises_its_reason`, `R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` | proved in links: the read, the use case's reason, the adapter's error, the decline (Finding 6) |
| `test_a_phase_without_a_result_model_adopts_none:2727` | reshaped | `R::test_adopt[a phase without a result model adopts None]` |  |
| `test_a_source_event_that_fails_validation_declines:2741` | reshaped | `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_recorded_event_that_is_no_run_is_a_value_error`, `tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[unreadable value]`, `tests/modules/workflow/adapters/test_runstore_recorded_runs.py::test_an_unreadable_run_raises_its_reason`, `R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` | proved in links, as the row above |
| `test_a_source_event_whose_payload_is_not_json_declines:2760` | reshaped | `tests/modules/runstore/adapters/test_db_events.py::test_run_lines_name_the_run_and_run_seq_of_a_payload_that_is_not_json`, `tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[unreadable]`, `tests/modules/workflow/adapters/test_runstore_recorded_runs.py::test_an_unreadable_run_raises_its_reason`, `R::test_adopt_declines[an unreadable source run declines, a source run with no events declines]` | proved in links, as the row above |
| `test_a_source_run_whose_ok_attempt_carries_retired_usage_keys_is_still_adopted:2776` | reshaped | `tests/modules/runstore/adapters/test_run_replay.py::test_an_attempt_sheds_the_retired_usage_keys_whatever_their_values` | the replay `ReadRecordedRun` reads through sheds them, so the run is read and adopted as any other (Finding 6) |
| `test_an_adopted_phase_keeps_the_recorded_start:2811` | reshaped | `R::test_adopt[the recorded result is returned without dispatching]` | the record carries `RECORDED_START` and `NOW` |
| `test_a_limit_hit_waits_for_the_reset_then_dispatches_again:2921` | reshaped | `R::test_a_limit_hit_waits_for_the_reset_then_dispatches_again`, `R::test_the_limit_wait_is_recorded_on_the_phase` | fake time: the sleeper moves the fake clock |
| `test_a_limit_hit_uses_up_neither_the_retry_budget_nor_the_free_redispatch:2942` | reshaped | `R::test_limit_waits[a limit hit spends neither the retry budget nor the free redispatch]` |  |
| `test_a_reset_beyond_the_cap_escalates_naming_the_reset_time:2958` | reshaped | `R::test_a_limit_hit_escalates[a reset beyond the cap escalates naming the reset time]` |  |
| `test_a_cap_of_zero_never_waits:2974` | reshaped | `R::test_a_limit_hit_escalates[a cap of zero never waits]` |  |
| `test_a_cap_above_the_wait_still_waits:2988` | reshaped | `R::test_limit_waits[a cap above the wait still waits]` |  |
| `test_an_unknown_reset_backs_off_a_fixed_time:2998` | reshaped | `R::test_limit_waits[an unknown reset backs off a fixed time]` |  |
| `test_an_unknown_reset_that_keeps_coming_back_escalates:3007` | reshaped | `R::test_a_limit_hit_escalates[an unknown reset that keeps coming back escalates]` |  |
| `test_a_stop_during_the_wait_interrupts_it_without_failing_the_phase:3017` | reshaped | `R::test_a_stop_interrupts_the_wait[a stop during the wait interrupts it without failing the phase]` |  |
| `test_the_default_stop_is_the_running_subtasks_signal:3044` | reshaped | `R::test_a_stop_interrupts_the_wait[a stop already requested interrupts before any sleep]`, `tests/kernel/test_stop.py::test_stop_requested_after_a_stop` | the runner is given a `StopCheck` (deviation "A limit wait asks a stop check it is given"); that it is given the running subtask's signal is wiring (Finding 8) |
| `test_the_turn_allowance_covers_the_waits_and_is_zero_when_waiting_is_off:3060` | reshaped | `W::test_turn_allowance` | a pure rule; `WalkService` sets it |
| `test_only_a_failing_exit_can_be_a_limit_hit:3070` | reshaped | `L::test_exit_verdict[a non-zero exit carries its limit hit, a non-zero exit without a limit has none, a clean exit drops a limit]`, `S::test_classify[a non-zero exit keeps its limit hit]` | the harness reads the log (Finding 3); a harness that reports no limit hands in `None` |
| `test_by_default_a_limit_hit_escalates_at_once_without_spending_any_budget:3088` | reshaped | `R::test_a_limit_hit_escalates[by default a limit hit escalates at once]`, `D::test_the_runner_settings_limit_defaults` | the default cap is 0 |
| `test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path:3109` | reshaped | `R::test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path` |  |
| `test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120` | reshaped | `tests/modules/runs/application/services/test_card_run_service.py::test_the_driver_is_built_once_from_the_recorded_started_run`, `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_waited]` | the run row reaches the driver; `WorkflowSubtaskWalker` hands its recorded limit wait to the walk, which waits out a limit the recording's run allowed |
| `test_the_default_runner_factory_without_a_recorded_run_is_refused_not_given_a_default_wait:3139` | left | — | by construction: the walker is built from a `Run` row, never from a run id it looks up, so no run without a row reaches it; none, by design |

## Added

- `D::test_the_dispatch_record_refuses`, `D::test_the_dispatch_record_defaults_its_timeout`,
  `D::test_the_dispatch_record_cannot_be_changed`, `D::test_a_harness_assignment_refuses_an_empty_name`: the records'
  rules, pinned in `am` by `tests/test_models.py`, not by this file.
- `L::test_exit_verdict[a timeout drops a limit, a missing exit code that is not a timeout is a harness error]`.
- `L::test_append_feedback`, `L::test_append_feedback_follows_the_process_safety_block`: `_append_feedback`, proved in
  `am` through the runner and `tests/test_prompt.py:1087`.
- `L::test_broken_gate_message`: `_broken_gate_message`, proved in `am` through the runner.
- `S::test_next_attempt[a gap stops the count, a plain file is not an attempt]` (Finding 5).
- `S::test_write_prompt[an earlier prompt is replaced]`, `S::test_write_prompt_refuses`: carried from
  `tests/test_prompt.py:562` and `:572`.
- `S::test_read_result[a folder is not a result file, no path with a model is a harness error, an unreadable file is
  schema invalid naming its error class]`, `S::test_classify[a clean exit with a limit is judged on the file]`.
- `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`: the port's fake and its disk adapter.
- `D::test_the_log_of_an_attempt_is_stdout_log`, `D::test_the_runner_settings_default_to_no_assignment_and_no_timeouts`,
  `D::test_the_runner_settings_cannot_be_changed`, `D::test_harness_names_compare_by_value`, and
  `tests/modules/workflow/domain/test_errors.py::test_a_launch_failure_carries_its_kind_and_message`,
  `tests/modules/workflow/domain/test_errors.py::test_a_busy_journal_is_a_runtime_error`: the runner's values.
- `tests/modules/workflow/application/logic/test_binding.py::test_bind_arguments`,
  `tests/modules/workflow/application/logic/test_binding.py::test_bind_arguments_refuses`,
  `tests/modules/workflow/application/logic/test_binding.py::test_gate_values`: `walk.py`'s binding rules, here because
  the runner needs them (card `c4d3cf88` maps `test_walk.py` onto them).
- `G::test_evaluate_gates`, `G::test_an_unbindable_gate_propagates`, `G::test_a_control_flow_signal_is_not_caught`: the
  shared evaluator on its own.
- `S::test_open_attempt`, `S::test_open_attempt_refuses`, and the `make_folder` rows of
  `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`.
- `tests/modules/workflow/application/ports/test_agent_launcher.py`: the launcher's fake against its port.
- `A::test_harnesses`, `A::test_launch`, `A::test_launch_refuses`, `A::test_every_launch_gets_a_fresh_unkilled_handle`.
- `tests/modules/harness/application/test_list_harnesses.py::test_list_harnesses`,
  `tests/modules/harness/application/test_build_command.py::test_build_command`.
- `R::test_the_phase_records`, `R::test_each_call_gets_its_own_redispatch`,
  `R::test_a_role_that_does_not_load_records_nothing`, `R::test_run_raises[an attempt folder that cannot be made]`,
  `R::test_the_redispatch[a usage-limit hit is never redispatched]`.
- `W::test_limit_deadline`, `W::test_the_texts`, `P::test_recorded_phase`, `P::test_adoptable_attempt`,
  `P::test_the_warnings`: the waits' and the adoption's pure rules.
- `D::test_the_recorded_values_are_frozen`,
  `tests/modules/workflow/domain/test_errors.py::test_an_unreadable_recorded_run_carries_its_reason`: the recorded run's
  values.
- `tests/modules/workflow/application/ports/test_sleeper.py`,
  `tests/modules/workflow/application/ports/test_recorded_runs.py`: the two ports' fakes;
  `tests/modules/workflow/adapters/test_system_sleeper.py`: the sleeper's adapter.
- `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]`, `R::test_limit_waits[a reset already past
  dispatches again without sleeping]`, `R::test_adopt[a gate warning does not stop the adoption]`,
  `R::test_adopt_propagates`.
