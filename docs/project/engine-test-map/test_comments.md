# Test map: `am` `tests/test_comments.py`

Source: `am` at `74cc2a0`, `tests/test_comments.py`, which tests `src/agent_manager/comments.py`. Card `96279f00` maps
the composers (l. 1-367); card `bf93cdf1` maps the outbox (`enqueue`, `flush`, l. 369-449; tests l. 771-1215).

Abbreviations: `C` is `tests/modules/runs/application/logic/test_comments.py`, `D` is
`tests/modules/runs/domain/test_comment.py`, `F` is `tests/modules/runs/application/services/test_comment_outbox_service.py`,
`W` is `tests/modules/runs/application/logic/test_outbox_warning.py`, `B` is
`tests/modules/runs/application/ports/test_runs_board.py`, `K` is
`tests/modules/runs/application/ports/test_outbox_records.py`, `O` is `tests/modules/runs/domain/test_outbox.py`, `G` is
`tests/modules/runs/domain/test_board.py`, `E` is `tests/modules/runs/domain/test_errors.py`.

## Findings

1. `compose_done` takes the walk's `results` mapping and not `SubtaskSummary`: `runs`' logic may import nothing of
   `workflow`. The caller passes `summary.results`; that it does is proved where `compose_done` is first called, the
   card run. Closed by card `0a562e16`:
   `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_ends` row `done` passes the
   drive's results, and `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[one_card_run]`
   compares the done comment's spec, plan and `Plan-Hash` lines, which come from them.
2. Queuing and posting (`enqueue`, `flush`), the post's author `unlit`, and recognising an already-posted comment by its
   last `unlit-key:` line are proved over `FakeOutboxRecords` and `FakeRunsBoard` (`F`). Closed by card `bf93cdf1`.
3. The rename to `unlit` (`unlit · …`, `unlit-key:`, `unlit resume|logs|status|run`) is the design's (P3 §5), and
   `as_unlit` (`tests/scenario/masking.py`) rewrites `am-key:` and the word `am` in the recordings, so the replay needs
   no deviation for it. None, by design.
4. The outbox reaches the run store and the board through `RunstoreOutboxRecords` and `BoardModuleRunsBoard`, in
   `unlit/bootstrap/` (an import from `runs` to `runstore`, `harness` or `workflow` closes the cycle of [test_runs.md,
   Finding 4](test_runs.md#findings); its tests lie in no tier). Closed by card `67fd98f3`:
   `tests/scenario/test_bootstrap_milestone_run.py::test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring`
   posts a run's comments through both; a flush writes each comment under `RunsBoard.write_lock`
   (`F::test_flush_calls_the_board_only_under_its_write_lock_once_per_row`), which is the repository's one board lock
   across processes
   (`tests/acceptance/test_composition.py::test_the_runs_board_write_lock_is_the_repositorys_board_lock_across_processes`).
5. Every failure to take the board's write lock is a counted board failure, a refusal as well as a timeout
   (`F::test_flush`, row `a refused board lock is a counted board failure`). None, by design.
   [engine-deviations.md](../engine-deviations.md#a-refused-board-lock-is-a-counted-outbox-failure)
6. The outbox's store side is its own port, `OutboxRecords`, and the board's is `RunsBoard` with the three operations
   the flush uses; the milestone's other store writes (`RunRecords`) and board operations come with the cards that
   first use them. None, by design.

## Where each name went

- `Comment` → `unlit/modules/runs/domain/comment.py`.
- `CAP`, `ELLIPSIS`, `key`, `agent_reason`, `compose_escalated`, `compose_done`, `compose_canceled`,
  `compose_base_failed`, `compose_run_end` and their private helpers (`_REASON_FIELDS`, `_field`, `_unlink`, `_cmd`,
  `_render`, `_RUN_OUTCOMES`, `_ref`, `_escalation`, `_next_command`) →
  `unlit/modules/runs/application/logic/comments.py`.
- `models.CANCELED`, `models.CANCELED_STATUSES` → `unlit/kernel/logic/canceled.py` (already there).
- `enqueue`, `flush`, `_post_one` → `CommentOutboxService.enqueue`, `.flush` in
  `unlit/modules/runs/application/services/comment_outbox_service.py` (`_post_one` is its flush's private step).
- `_warning` → `outbox_warning` in `unlit/modules/runs/application/logic/outbox_warning.py`.
- `store_outbox.COMMENT_ATTEMPTS` → the store's; `runs` reads it as `FailureCount.limit`
  (`unlit/modules/runs/domain/outbox.py`).
- The in-file `FakeBoard` (`down`, `fail_cards`, `lock_timeout`) → `FakeRunsBoard` (`down`, `failing`, `lock_error`) in
  `tests/fakes/fake_runs_board.py`.
- `_Crash`, `CrashOnFirstMark` → `FakeOutboxRecords`' scripted `mark_comment_posted` error
  (`tests/fakes/fake_outbox_records.py`).
- `board.BoardError`, `locks.LockTimeoutError` → `BoardError`, `BoardLockError` in `unlit/modules/runs/domain/errors.py`.

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cap_is_1500:55` | moved | `C::test_cap_is_1500` | also asserts `ELLIPSIS` is the one character `…` |
| `test_comment_is_frozen:59` | carried | `D::test_comment_is_frozen` | |
| `test_key_joins_run_card_and_event:65` | carried | `C::test_key_joins_run_card_and_event` | |
| `test_agent_reason_reads_the_critic_reason_for_both_validate_phases:70` | reshaped | `C::test_agent_reason_reads_the_critic_reason_for_both_validate_phases` | `CriticResult` is a dict |
| `test_agent_reason_reads_blocked_reason_for_implement:76` | reshaped | `C::test_agent_reason_reads_blocked_reason_for_implement` | `ImplementResult` is a dict |
| `test_agent_reason_joins_unresolved_blockers_for_review:81` | reshaped | `C::test_agent_reason_joins_unresolved_blockers_for_review` | `ReviewResult` is a dict |
| `test_agent_reason_reads_plain_mappings_too:86` | carried | `C::test_agent_reason_reads_plain_mappings_too` | |
| `test_agent_reason_is_none_without_a_failure_field:104` | reshaped | `C::test_agent_reason_is_none_without_a_failure_field` | the seven cases, results as dicts |
| `test_escalated_with_a_reason_golden_body:119` | moved | `C::test_escalated_with_a_reason_golden_body` | |
| `test_escalated_without_a_reason_has_no_quoted_text:136` | moved | `C::test_escalated_without_a_reason_has_no_quoted_text` | |
| `test_escalated_without_a_detail_omits_the_detail_line:151` | carried | `C::test_escalated_without_a_detail_omits_the_detail_line` | |
| `test_escalated_keys_are_lease_token_scoped:157` | moved | `C::test_escalated_keys_are_lease_token_scoped` | |
| `test_a_10000_char_reason_is_cut_first_and_the_key_line_survives:166` | moved | `C::test_a_10000_char_reason_is_cut_first_and_the_key_line_survives` | |
| `test_agent_card_refs_are_broken_so_they_create_no_backlink:183` | carried | `C::test_agent_card_refs_are_broken_so_they_create_no_backlink` | |
| `test_runs_of_three_brackets_are_fully_broken:189` | carried | `C::test_runs_of_three_brackets_are_fully_broken` | |
| `test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut:195` | moved | `C::test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut` | |
| `test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands:202` | moved | `C::test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands` | |
| `test_done_fresh_golden_body:242` | reshaped | `C::test_done_fresh_golden_body` | `results` dict for `SubtaskSummary` |
| `test_done_resumed_golden_body:261` | reshaped | `C::test_done_resumed_golden_body` | `results` dict for `SubtaskSummary` |
| `test_done_carries_no_agent_text:280` | reshaped | `C::test_done_carries_no_agent_text` | `report`, `fix_summary`, `tail` in the input dicts; holds for a card with no own step: an own step's advice reaches the done comment (engine-deviations.md, "A card's done comment carries the advice of its own steps") |
| `test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash:286` | reshaped | `C::test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash` | `results` dict for `SubtaskSummary` |
| `test_canceled_golden_body:309` | moved | `C::test_canceled_golden_body` | |
| `test_cancel_comment_header_is_canceled:330` | moved | `C::test_cancel_comment_header_is_canceled` | |
| `test_cancel_comment_key_keeps_legacy_spelling:341` | moved | `C::test_cancel_comment_key_keeps_legacy_spelling` | |
| `test_compose_cancelled_is_gone:353` | carried | `C::test_compose_cancelled_is_gone` | |
| `test_base_failed_golden_body_goes_on_the_story:357` | moved | `C::test_base_failed_golden_body_goes_on_the_story` | |
| `test_run_end_golden_bodies:467` | moved | `C::test_run_end_golden_bodies` | four cases |
| `test_run_end_reports_an_integrate_failure:474` | moved | `C::test_run_end_reports_an_integrate_failure` | |
| `test_run_end_names_the_story_an_integrate_conflict_stopped_at:497` | carried | `C::test_run_end_names_the_story_an_integrate_conflict_stopped_at` | |
| `test_run_end_of_a_cancel_that_escalated_names_the_escalated_card:512` | moved | `C::test_run_end_of_a_cancel_that_escalated_names_the_escalated_card` | |
| `test_run_end_comment_reads_either_cancel_key:597` | moved | `C::test_run_end_comment_reads_either_cancel_key` | 2 × 3 cases |
| `test_run_end_comment_reads_a_cancel_when_the_other_key_is_false:607` | moved | `C::test_run_end_comment_reads_a_cancel_when_the_other_key_is_false` | |
| `test_run_end_comment_ignores_a_false_cancel_key:620` | moved | `C::test_run_end_comment_ignores_a_false_cancel_key` | |
| `test_run_end_of_a_cancel_with_an_integrated_branch_relaunches:633` | moved | `C::test_run_end_of_a_cancel_with_an_integrated_branch_relaunches` | |
| `test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled:656` | moved | `C::test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled` | |
| `test_run_end_without_a_total_reports_the_count_alone:668` | carried | `C::test_run_end_without_a_total_reports_the_count_alone` | |
| `test_run_end_keys_are_lease_token_scoped:673` | carried | `C::test_run_end_keys_are_lease_token_scoped` | |
| `test_run_end_escapes_brackets_in_an_integrate_detail:680` | carried | `C::test_run_end_escapes_brackets_in_an_integrate_detail` | |
| `test_run_end_of_an_unknown_payload_does_not_raise:687` | moved | `C::test_run_end_of_an_unknown_payload_does_not_raise` | |
| `test_agent_reason_skips_empty_review_blockers:692` | carried | `C::test_agent_reason_skips_empty_review_blockers` | |
| `test_escalated_detail_brackets_are_broken:697` | carried | `C::test_escalated_detail_brackets_are_broken` | |
| `test_an_over_cap_detail_drops_the_reason_and_still_fits:703` | moved | `C::test_an_over_cap_detail_drops_the_reason_and_still_fits` | |
| `test_done_lists_only_the_verify_commands_that_passed:716` | reshaped | `C::test_done_lists_only_the_verify_commands_that_passed` | a new `results` dict, nothing mutated |
| `test_canceled_without_a_phase_omits_the_stopped_before_line:731` | moved | `C::test_canceled_without_a_phase_omits_the_stopped_before_line` | |
| `test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut:749` | moved | `C::test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut` | |
| `test_enqueue_queues_one_pending_row_per_key:821` | carried | `F::test_enqueue_queues_one_pending_row_per_key` | over `FakeOutboxRecords` |
| `test_a_legacy_queued_cancel_comment_is_not_queued_again:852` | carried | `F::test_a_legacy_queued_cancel_comment_is_not_queued_again` | the legacy body speaks as `unlit` |
| `test_enqueue_on_a_taken_over_store_raises_and_writes_no_row:870` | reshaped | `F::test_enqueue_on_a_refusing_store_raises_and_writes_no_row` | the lost lease is scripted (a test-local `BaseException`), and a `RecordsRefusedError` is a second row; taking a lease over is `runstore`'s |
| `test_flush_posts_pending_rows_oldest_first_as_am:964` | reshaped | `F::test_flush`, `F::test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now` | row `pending comments are posted oldest first as unlit`; author `unlit`; the mark's time is the injected clock's |
| `test_flush_calls_the_board_only_under_its_write_lock_once_per_row:989` | carried | `F::test_flush_calls_the_board_only_under_its_write_lock_once_per_row` | also `call_dirs` and the lock free after |
| `test_flush_filters_by_run_and_cards:1007` | reshaped | `F::test_flush` | rows `the card filter keeps only the cards named`, `the run filter keeps only that run's comments`, `an empty card filter posts nothing` |
| `test_flush_with_nothing_pending_never_touches_the_board:1028` | carried | `F::test_flush_with_nothing_pending_never_touches_the_board` | also no clock read |
| `test_a_crash_between_post_and_mark_never_double_posts:1037` | carried | `F::test_a_crash_between_post_and_mark_never_double_posts` | the crash is `FakeOutboxRecords`' scripted mark error |
| `test_flush_recognises_a_posted_body_with_trailing_whitespace:1060` | reshaped | `F::test_flush` | row `a comment already posted with trailing whitespace is reused` |
| `test_flush_recognises_a_legacy_cancel_comment_already_on_the_board:1075` | reshaped | `F::test_flush` | row `a legacy cancel comment already on the board is reused` |
| `test_flush_ignores_comments_whose_last_line_is_another_key:1097` | reshaped | `F::test_flush` | row `a comment ending in another key or quoting the marker is not a match` |
| `test_board_down_leaves_rows_pending_with_warnings_then_posts_them_later:1117` | reshaped | `F::test_flush`, `F::test_board_down_leaves_rows_pending_then_posts_them_later` | row `a board that is down leaves every comment pending with one warning each`; the later post is the standalone test |
| `test_a_board_lock_timeout_is_a_counted_board_failure:1141` | reshaped | `F::test_flush`, `F::test_a_board_lock_timeout_reaches_no_board_operation` | row `a board lock timeout is a counted board failure` |
| `test_three_failures_abandon_a_row_with_one_warning:1156` | carried | `F::test_three_failures_abandon_a_row_with_one_warning_each_flush` | |
| `test_one_failing_card_does_not_block_the_others:1182` | reshaped | `F::test_flush` | row `one failing card does not block the others` |
| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | carried | `F::test_a_lost_lease_while_marking_propagates_and_counts_no_failure` | the lost lease is a test-local `BaseException` |

## Added

- `C::test_agent_reason_and_done_read_attributes_as_well_as_keys`: a frozen dataclass as the `implement`, `review` and
  `spec` results: `agent_reason` and `compose_done` read attributes as they read keys.
- `C::test_every_comment_speaks_as_unlit`: every composer's first line starts `unlit · `, its last `unlit-key: `, and no
  line holds the word `am` or `am-key`.
- `C::test_a_bodys_last_line_is_its_key`: every composer's last line, over-cap bodies too, is `unlit-key: <key>`.
- `C::test_an_escalation_row_without_a_subtask_is_skipped`: the first `escalations` row with a subtask is the one named.
- `C::test_a_payload_with_garbage_rows_still_composes`: `stopped` rows and `integrated` given as strings compose with no
  `parked:` or `integrated:` line.
- `F::test_flush`, row `a refused board lock is a counted board failure`: a `BoardLockError` of kind `OSError` is
  counted with one warning (the deviation).
- `F::test_flush`, row `a card gone from the board is a counted failure`: the board's `EntityNotFoundError` is counted,
  the other card posted.
- `F::test_flush`, row `the first matching comment wins`: two comments ending with the key; the older one's id is
  marked.
- `F::test_flush`, row `the third failure abandons the comment with one warning`: the abandon wording at the limit.
- `F::test_flush`, row `an abandoned comment is never posted`: the flush reads only pending comments.
- `F::test_a_failure_is_counted_after_the_lock_is_left`: the failure is counted with the lock free, the mark with it
  held.
- `F::test_a_store_refusal_while_reading_propagates_before_the_board_is_touched`: a `RecordsRefusedError` from
  `pending_comments`, the board never called.
- `F::test_a_store_refusal_while_marking_propagates_and_counts_no_failure`: a `RecordsRefusedError` from
  `mark_comment_posted`, nothing counted, the lock left.
- `W::test_the_warning_says_retry_or_abandoned`, `W::test_the_warning_ends_with_the_error_s_text_as_given`: the two
  wordings, the boundary, the error's text as given.
- `B::test_a_scripted_failure_reaches_nothing`, `B::test_a_scripted_lock_error_raises_on_entry_and_holds_nothing`, and
  the rest of `B`: `FakeRunsBoard` against `RunsBoard`'s contract.
- `K::test_a_key_already_queued_in_any_state_is_left_as_it_was`, `K::test_the_filters`, and the rest of `K`:
  `FakeOutboxRecords` against `OutboxRecords`' contract.
- `O::test_a_failure_count_is_abandoned_from_its_limit`: `FailureCount.abandoned` at the boundary; `O` also pins both
  values frozen.
- `G::test_a_board_comment_ignores_an_unknown_key`.
- `E::test_a_board_error_carries_the_board_s_message_and_kind`,
  `E::test_a_board_lock_error_carries_its_kind_and_is_not_a_board_error`,
  `E::test_a_records_refusal_names_its_kind_before_its_message`.
