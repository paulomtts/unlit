# Test map: `am` `tests/runtime/test_checkpoint.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_checkpoint.py`, which tests `src/agent_manager/runtime/checkpoint.py`.
Card `3a6bd80f`. Not to be confused with [test_checkpoints.md](test_checkpoints.md), the store's.

## Findings

1. `WalkService` sets `RunDeps.checkpoints` to a `CheckpointService` over the `CheckpointJournal` it holds; composing it
   with `RunstoreJournal` and `SystemClock` is the composition root's. Milestone 5.
2. `StoreRunJournal.save_checkpoint` is tested against a `Mock(spec=DbRunStore)`; no test saves a checkpoint end to end
   through the controller into a real run database, since no process holds a run yet. Milestone 5.

## Where each name went

| `am` name (`am:runtime/checkpoint.py`) | `unlit` place |
|---|---|
| `Parked` | `unlit/modules/workflow/domain/errors.py` |
| `save` | `unlit/modules/workflow/adapters/checkpoint_hooks.py::CheckpointHooks.save`, with `CheckpointService.save` (`unlit/modules/workflow/application/services/checkpoint_service.py`) |
| `_floor` | `floor_turn` (`unlit/modules/workflow/application/logic/checkpoint_floor.py`) and `CheckpointService.save` |
| the next turn (`current_turn` or `queue[0]`) | `NextTurn.of` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `before_turn`, `on_pause` | `unlit/modules/workflow/adapters/checkpoint_hooks.py::CheckpointHooks` |
| `walk._utcnow()` for `saved_at` | the `wall_clock` `Clock` injected into `CheckpointService` |
| `deps.store.save_checkpoint` | the `CheckpointJournal` port, with the `RunstoreJournal` adapter over `runstore`'s `SaveCheckpoint` (`RunJournal.save_checkpoint`, `StoreRunJournal`, `ClosedRunJournal`) |

## Tests

`E` is `tests/modules/workflow/domain/test_errors.py`; `C` is `tests/modules/workflow/domain/test_checkpoint.py`; `F`
is `tests/modules/workflow/application/logic/test_checkpoint_floor.py`; `S` is
`tests/modules/workflow/application/services/test_checkpoint_service.py`; `H` is
`tests/modules/workflow/adapters/test_checkpoint_hooks.py`; `J` is `tests/modules/workflow/adapters/test_runstore_journal.py`;
`RS` is `tests/modules/runstore/application/test_save_checkpoint.py`; `SJ` is
`tests/modules/runstore/adapters/test_store_run_journal.py`; `CJ` is
`tests/modules/runstore/adapters/test_closed_run_journal.py`; `D` is `tests/modules/workflow/domain/test_run_state.py`. `T` is `tests/modules/workflow/adapters/test_pygents_engine.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_parked_names_the_phase_it_stopped_before:71` | moved | `E::test_parked_names_the_phase_it_stopped_before` | also pins that it is not a `RuntimeError` |
| `test_hook_without_a_run_does_nothing:79` | moved | `H::test_hook_without_a_run_does_nothing` | no run, so no writer to look at: the turn ran and nothing raised |
| `test_save_without_a_run_does_nothing:97` | reshaped | `H::test_save_without_a_run_does_nothing` | also with a run and no writer; the agent is never read |
| `test_every_turn_is_checkpointed_before_it_runs:123` | reshaped | `H::test_every_turn_is_saved_before_it_runs`, `T::test_a_clean_walk_ends_done_with_every_result` | the hook saves; the walk ends with the `done` row |
| `test_an_escalation_writes_an_escalated_row:150` | reshaped | `T::test_a_failed_step_escalates_keeping_earlier_results_and_warnings` | |
| `test_an_error_outside_a_phase_writes_an_escalated_row:201` | reshaped | `H::test_a_hook_error_propagates_out_of_the_run`, `T::test_an_error_outside_any_phase_escalates_at_question_mark` | |
| `test_before_turn_saves_every_turn_and_only_on_pause_parks:233` | reshaped | `H::test_a_pause_saves_parked_and_raises_parked_before_the_next_turn`, `T::test_a_stop_from_inside_a_step_stops_before_the_next_phase` | the `stopped` summary names the phase from `Parked` |
| `test_a_checkpoint_never_reads_the_injected_clock:282` | reshaped | `S::test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock` | the six phase-row reads are card `ce03275f`'s, already pinned |
| `test_an_engine_error_writes_no_after_run_row:307` | reshaped | `T::test_an_engine_error_propagates_and_writes_no_after_run_row` | |
| `test_the_turn_checkpoint_records_the_runners_derived_timeout:359` | reshaped | `T::test_the_turn_checkpoint_records_the_derived_timeout` | the launcher seconds come from `WalkPlan.launcher_timeout` |
| `test_a_runner_without_timeout_for_keeps_the_declared_timeout:381` | reshaped | `T::test_without_a_launcher_timeout_the_declared_timeout_is_saved` | |
| `test_an_agent_turn_records_the_highest_attempt_on_disk:453` | moved | `S::test_an_agent_turn_records_the_highest_attempt_on_disk` | |
| `test_an_agent_turn_with_no_attempts_records_floor_zero:461` | moved | `S::test_an_agent_turn_with_no_attempts_records_floor_zero` | |
| `test_a_parked_row_records_the_floor_of_its_queue_head:467` | moved | `S::test_a_parked_row_records_the_floor_of_its_queue_head` | |
| `test_the_turn_in_flight_wins_over_the_queue_head:475` | reshaped | `F::test_floor_turn[the turn in flight wins over the queue head]`, `S::test_no_floor_for_a_turn_the_rule_refuses[an in-flight step]` | |
| `test_a_step_head_records_no_floor:481` | reshaped | `F::test_floor_turn[a step head]`, `S::test_no_floor_for_a_turn_the_rule_refuses[a step head]` | |
| `test_an_unknown_phase_records_no_floor:487` | reshaped | `F::test_floor_turn[an unknown phase]`, `S::test_no_floor_for_a_turn_the_rule_refuses[an unknown phase]` | |
| `test_an_agent_with_no_next_turn_records_no_floor:494` | reshaped | `F::test_floor_turn[no next turn, turn, no next turn, parked]`, `S::test_no_floor_for_a_turn_the_rule_refuses[no next turn, turn, no next turn, parked]` | the same 2 rows |
| `test_after_run_rows_record_no_floor:501` | moved | `S::test_after_run_rows_record_no_floor[done, escalated]` | the rule's half is `F::test_floor_turn[an after-run row, done, an after-run row, escalated]` |
| `test_a_store_without_a_run_records_no_floor:520` | reshaped | `S::test_a_walk_without_a_run_records_no_floor` | "a store with no `run_id`" is a `CheckpointService` built with `run=None` |
| `test_a_matching_adoption_is_carried_unchanged:529` | moved | `S::test_a_matching_adoption_is_carried_unchanged` | also pins that `deps.adopt` is the same object after the save |
| `test_a_non_matching_adoption_is_recomputed:547` | moved | `S::test_a_non_matching_adoption_is_recomputed[another loop, another phase]` | the same 2 rows |

## Added

- `C::test_next_turn_of_a_state`, `C::test_a_turn_without_its_phase_is_a_key_error`,
  `C::test_a_checkpoint_record_is_frozen`: the next-turn rule and the record, on their own.
- `F::test_an_after_run_row_never_reads_the_state`: a `done` row does not look at the state.
- `S::test_a_gap_stops_the_attempt_count`: the floor counts attempt folders in a row only.
- `S::test_a_walk_without_a_run_ignores_a_carried_adoption`: no run, no floor, even with an adoption for the turn.
- `S::test_a_carried_adoption_stays_for_the_next_save`: the adoption is read, never consumed.
- `S::test_the_record_carries_the_workflow_and_the_state`, `S::test_a_save_outside_a_held_run_propagates_the_journals_refusal`.
- `S::test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed`: a carried floor the source run cannot
  back is recomputed from this run.
- `H::test_save_hands_the_writer_the_agents_state`, `H::test_an_agent_not_tagged_subtask_is_not_saved`,
  `H::test_a_pause_with_no_writer_still_parks`, `H::test_on_pause_without_a_run_does_nothing`,
  `H::test_a_pause_with_no_turn_to_run_is_an_engine_error`, `H::test_a_restored_turn_in_flight_is_the_one_parked_before`,
  `H::test_a_hook_error_propagates_out_of_the_run`, `H::test_a_failed_parked_save_propagates_instead_of_parked`.
- `J::test_a_checkpoint_is_sent_as_a_save_checkpoint_command`, `J::test_an_adoption_has_the_floor_entrys_fields`, and
  the `a checkpoint` rows of `J::test_a_recorded_write_returns_nothing`, `J::test_a_busy_refusal_is_journal_busy` and
  `J::test_any_other_refusal_is_an_engine_error`.
- `RS::test_save_checkpoint_result`, `RS::test_a_type_error_from_the_journal_propagates`.
- `SJ::test_a_checkpoint_is_handed_to_the_store`, `SJ::test_a_floor_entry_has_the_turn_floors_fields`, and the
  `a checkpoint` row of `SJ::test_a_busy_store_error_propagates_as_the_same_object`.
- `CJ::test_the_closed_journal_refuses_every_write[a checkpoint]`.
- `D::test_run_deps_start_with_no_adoption` also pins `checkpoints is None`.
