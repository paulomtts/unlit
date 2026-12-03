# Test map: `am` `tests/test_dispatch.py`

Source: `am` at `74cc2a0`, `tests/test_dispatch.py`, which tests `src/agent_manager/dispatch.py`: `next_attempt`,
`resolve_target`, `build_dispatch`, `classify`, `read_result`, `_append_feedback`, `_broken_gate_message`, the runner of
an agent phase (`AgentRunner`), its usage-limit waits and `adopt`. Card `d0d50a8e` maps the whole file; it brings lines
1-380 of `dispatch.py`, and the rows it does not bring are `left` naming the card that does.

No seam case exists for this card: the launcher's `steps.json` has no `dispatch`, `classify` or `resolve_target` call,
so there is no `steps_seam_*.md` for it.

## Findings

1. **The harness names and the default harness are given to `resolve_target`** by its caller; no test proves they are
   the `harness` module's real adapters and its default. Closed by card `bc8bb7ca` (03.4.4.3).
2. **`next_attempt` takes the card's folder**; no test proves that folder is the run tree's (`StoreLayout`'s). Closed by
   card `bc8bb7ca` (03.4.4.3).
3. **`classify` takes the limit hit already read** by the `harness` module (`Launched.limit`), so `am`'s `clock` and
   `adapter.limit_hit` parameters are gone; the reading is proved by
   `tests/modules/harness/application/services/test_launch_service.py`. None, by design.
4. **`ProcessEnd` carries no log path**, so `classify` cannot read the log as a result: `am`'s "stdout is never the
   channel" holds by construction as well as by the row `a good log does not rescue a bad result file`. None, by
   design.
5. **`next_attempt` counts attempt folders only**, a deviation recorded in `docs/project/engine-deviations.md`. None,
   by design.
6. **`Adopted` is not brought**: nothing here uses it, and an unused value is dead code. Closed by card `cc440b98`
   (03.4.4.4).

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
| `STDOUT_NAME`, `_spawn_kwargs`, `AgentRunner` and the rest of the runner | card `bc8bb7ca` (03.4.4.3) |
| `Adopted`, `_recorded_phase`, `MAX_LIMIT_WAITS`, `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`, `UNKNOWN_RESET_RETRIES`, `LIMIT_POLL`, `Clock`, `_utcnow` | card `cc440b98` (03.4.4.4) |

## Tests

`D` is `tests/modules/workflow/domain/test_dispatch.py`, `L` `tests/modules/workflow/application/logic/test_dispatch.py`,
`S` `tests/modules/workflow/application/services/test_attempt_service.py`. 28 rows are mapped and 110 are `left`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_first_attempt_is_numbered_one:60` | reshaped | `S::test_next_attempt[the first attempt is numbered one]` | over `FakeDispatchFiles` |
| `test_an_existing_attempt_directory_is_never_reused:64` | reshaped | `S::test_next_attempt[existing attempts are never reused]` | |
| `test_attempt_numbers_are_per_phase:73` | reshaped | `S::test_next_attempt[numbers are per phase]` | |
| `test_next_attempt_is_one_past_paths_highest_attempt:79` | reshaped | `S::test_next_attempt[one attempt existing is two, three attempts existing is four]` | it monkeypatched a private seam; the count itself is proved |
| `test_next_attempt_equals_highest_attempt_plus_one_on_disk[3]:93` | reshaped | `S::test_next_attempt[the first attempt is numbered one, one attempt existing is two, three attempts existing is four]` | a plain file and a gap are rows of their own (Finding 5) |
| `test_the_attempt_directory_is_outside_the_worktree:101` | left | — | the attempt folder's place is `StoreLayout.attempt_path`'s ([test_paths.md](test_paths.md)); making it for an attempt is card `bc8bb7ca` (03.4.4.3) |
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
| `test_a_valid_result_with_passing_gates_is_the_phase_result:613` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_injected_launcher_is_the_only_way_a_process_could_start:631` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_outcome_is_journalled_on_the_attempt:664` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_engine_never_opens_the_harness_log[3]:703` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_timed_out_attempt_journals_its_duration_and_no_usage:748` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_persistently_invalid_result_retries_to_max_attempts_then_fails:767` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_non_json_result_is_schema_invalid_and_retried:793` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_two_harness_errors_fail_the_phase_as_today:808` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_non_zero_exit_is_harness_error:838` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_timeout_is_harness_error_and_the_log_survives:851` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_harness_error_is_redispatched_once_and_the_second_attempt_can_succeed:876` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_an_ok_first_attempt_dispatches_once:894` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_brief_carries_no_harness_error_feedback:906` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_the_redispatch_warning_names_the_journalled_attempt_number:922` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_does_not_consume_the_retry_budget:941` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_plus_a_spent_retry_budget_stops_at_budget_plus_one:957` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_harness_error_after_a_schema_retry_is_still_redispatched:975` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_second_harness_error_after_a_schema_retry_fails_the_phase:997` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_phase_with_no_retry_block_still_gets_the_redispatch:1017` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_broken_gate_on_the_redispatch_fails_at_once:1032` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_non_zero_exit_is_redispatched:1049` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_timeout_is_never_redispatched:1061` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | left | — | card `bc8bb7ca` (03.4.4.3): the runner factory |
| `test_runners_do_not_share_one_overrides_table:1185` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_each_attempt_journals_the_timeout_resolved_for_its_phase:1202` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_the_launcher_receives_the_resolved_timeout:1226` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_redispatch_keeps_the_phase_timeout:1246` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_timed_out_attempt_under_an_override_is_dispatched_once_with_it:1265` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_timeout_is_not_a_runner_field:1288` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_result_less_phase_redispatches_a_bad_exit:1302` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_launcher_exception_is_not_redispatched:1324` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_retryable_gate_failure_re_dispatches_with_the_gate_detail:1344` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_failure_outside_retry_on_is_not_retried:1369` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_failure_keeps_the_dispatch_s_own_result:1385` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_that_raises_stops_after_one_dispatch:1403` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_agent_runner_maps_a_broken_gate_to_a_fatal_gate_failed[3]:1479` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_a_warning_gate_passes_and_warns_exactly_once:1499` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_failing_gate_records_the_rendered_message_as_the_detail:1517` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_an_unbindable_gate_parameter_propagates_as_engine_error:1543` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_warning_before_a_failing_gate_is_kept_once:1567` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_result_less_phase_still_runs_its_gates_against_none:1585` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_control_flow_signal_from_a_gate_is_not_caught:1608` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_agent_runner_takes_a_failing_verdict_from_the_shared_evaluator:1622` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_agent_runner_maps_a_broken_verdict_from_the_shared_evaluator_to_fatal:1651` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_a_phase_with_no_retry_block_dispatches_exactly_once:1676` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_phase_with_no_result_model_declared_needs_no_table_entry:1693` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_phase_validates_its_result_and_returns_the_json_dump:1742` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_result_missing_path_is_schema_invalid_and_fails_the_phase:1759` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_attempt_that_writes_no_result_file_is_a_harness_error:1776` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_an_unregistered_result_model_is_a_named_engine_error:1790` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_context_with_no_worktree_is_a_named_engine_error:1805` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_failed_attempt_row_write_leaves_neither_line_nor_row:1818` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_all_four_outcome_names_are_journalled_as_distinct_values:1842` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_an_unexpected_error_mid_attempt_still_closes_the_phase:1879` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_busy_record_propagates_without_a_failed_phase_record[2]:1903` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_default_runner_carries_the_shipped_result_model_table:1943` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_production_runner_factory_carries_the_shipped_table:1961` | left | — | card `bc8bb7ca` (03.4.4.3): the runner factory |
| `test_the_prompt_the_launcher_is_pointed_at_is_the_full_brief:1992` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_the_result_contract_embeds_the_phases_result_schema:2013` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_phase_with_no_declared_result_gets_no_result_contract:2028` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_the_journalled_prompt_path_is_the_file_the_launcher_was_pointed_at:2051` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_role_with_no_methodology_still_composes_a_brief:2083` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_methodology_documents_own_headings_survive_into_the_brief:2099` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_prompt_that_cannot_be_written_is_a_named_engine_error:2116` | left | — | card `bc8bb7ca` (03.4.4.3): through the runner; the refusal is proved by `S::test_write_prompt_refuses` |
| `test_a_retry_prompt_carries_the_feedback_after_exactly_one_contract:2142` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_a_third_attempt_accumulates_both_feedback_blocks_with_one_contract:2162` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_each_attempts_prompt_names_its_own_result_path:2186` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_retry_changes_only_the_result_path_and_the_feedback:2204` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_accumulated_feedback_blocks_keep_the_order_they_were_produced:2226` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_result_class_is_used_directly:2254` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_result_class_wins_over_a_same_named_table_entry:2271` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_phase_model_retry_is_honoured:2294` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_phase_model_retry_does_not_retry_an_outcome_outside_on:2313` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_launcher_that_declares_on_spawn_gets_the_bridge_calls_hook:2350` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_a_launcher_that_declares_on_spawn_gets_none_outside_a_bridge_call:2366` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_adopt_returns_the_recorded_result_without_dispatching:2494` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopted_is_a_frozen_plain_value:2508` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_attempt_at_or_below_the_floor_is_not_adopted:2516` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_orphaned_attempt_is_never_adopted:2526` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_result_that_no_longer_validates_is_declined[3]:2560` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_gate_that_fails_now_declines:2583` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_gate_that_raises_now_declines_rather_than_raising:2596` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_reads_the_journal_not_the_projection:2613` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_reads_another_runs_journal:2624` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_finds_the_card_under_any_story_of_the_source_run:2650` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_phase_or_card_the_source_run_never_recorded_adopts_nothing_silently:2668` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_the_highest_ok_attempt_above_the_floor_is_adopted:2688` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_run_with_no_events_declines:2707` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_phase_without_a_result_model_adopts_none:2727` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_event_that_fails_validation_declines:2741` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_event_whose_payload_is_not_json_declines:2760` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_run_whose_ok_attempt_carries_retired_usage_keys_is_still_adopted:2776` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_adopted_phase_keeps_the_recorded_start:2811` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_limit_hit_waits_for_the_reset_then_dispatches_again:2921` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_limit_hit_uses_up_neither_the_retry_budget_nor_the_free_redispatch:2942` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_reset_beyond_the_cap_escalates_naming_the_reset_time:2958` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_cap_of_zero_never_waits:2974` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_cap_above_the_wait_still_waits:2988` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_an_unknown_reset_backs_off_a_fixed_time:2998` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_an_unknown_reset_that_keeps_coming_back_escalates:3007` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_stop_during_the_wait_interrupts_it_without_failing_the_phase:3017` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_stop_is_the_running_subtasks_signal:3044` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_turn_allowance_covers_the_waits_and_is_zero_when_waiting_is_off:3060` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_only_a_failing_exit_can_be_a_limit_hit:3070` | reshaped | `L::test_exit_verdict[a non-zero exit carries its limit hit, a non-zero exit without a limit has none, a clean exit drops a limit]`, `S::test_classify[a non-zero exit keeps its limit hit]` | the harness reads the log (Finding 3); a harness that reports no limit hands in `None` |
| `test_by_default_a_limit_hit_escalates_at_once_without_spending_any_budget:3088` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path:3109` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_runner_factory_without_a_recorded_run_is_refused_not_given_a_default_wait:3139` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |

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
