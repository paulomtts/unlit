# Test map: `am` `tests/test_board.py`

Source: `am` at `74cc2a0`, `tests/test_board.py` (70 test functions). Card `3f7d3404`.

`am`'s `board.py` ran the `brd` binary: it built an argv, ran it with the body on stdin, and decoded the JSON envelope
it printed. `BoardModuleBoard` (`unlit/modules/workflow/adapters/board_module_board.py`) calls the `board` module's
controller in-process and translates its result variants, so every test of argv building, of the process, of stdin
and of the envelope is `left`: an in-process board has no argv, no process and no envelope. The tests `am` ran against
a real `brd` are reshaped into tests of the wired adapter against the real board module and the real lock
(`tests/acceptance/test_workflow_board.py`), and into tests of the adapter's translation over stubs
(`tests/modules/workflow/adapters/test_board_module_board.py`).

Abbreviations: `A` is `tests/acceptance/test_workflow_board.py`; `U` is
`tests/modules/workflow/adapters/test_board_module_board.py`; `D` is `tests/modules/workflow/domain/test_board.py`; `E`
is `tests/modules/workflow/domain/test_errors.py`.

## Findings

1. The contract's cases run on the real board alone (`A`, acceptance, over the wired adapter): the port test that
   repeated them over a fake is gone, and the meta-test proves every row of `## The contract on the real board` names
   tests that exist. Closed by card `f910f5f1`.
2. The workflow controller had no use case "write a card's status and roll it up" (milestone design §3).
   `WorkflowController.set_card_status` (card `8742a042`) is that use case. The rollup runs over the real board of a
   wired program in its integration tests ([test_rollup.md](test_rollup.md)) and the adapter's lock over the real board
   (`A`). Closed by card `77cfa7d5`: the replay of `one_card_run`, which left with the scenario tier (milestone M11,
   owner decision 12-09), rolled the subtask's `done` up to its story and milestone on the real board; the recording
   stays in `tests/recordings`.
3. `show` of an issue's or a document's id is refused by the adapter as `CardNotFoundError`, where `am` answered the
   issue as a card; see [engine-deviations.md](../engine-deviations.md). None, by design.
4. A comment body holding `[[card-id]]` also makes a link ref on the real board; the port's records carry no refs, and
   no engine code reads them. None, by design.
5. The wired adapter waits the harness's default ten minutes for the lock; no setting changes it, so a zero wait is
   proved only on the adapter over a stub harness (`U`). Milestone 5.
6. The board's release rule (`derived_status.py`) is proved on the real board (`A`): a blocker releases on `done`,
   `merged`, `canceled` or `archived`, or when it has children and all are released. The real board refuses to seed a
   blocker id it does not hold, so that case, which only a fake could reach, was dropped as fake-only. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `board.py`: `show`, `tree`, `roots`, `set_status`, `comment_add`, `comment_list`, `write_lock` | `BoardModuleBoard` in `unlit/modules/workflow/adapters/board_module_board.py`, implementing `BoardPort` |
| `board.py`: `BoardError` | `unlit/modules/workflow/domain/errors.py`, without `argv` and `exit_code` |
| `locks.LockTimeoutError`, `locks.LockOrderError` raised by `write_lock` | `BoardLockError` in `unlit/modules/workflow/domain/errors.py`, its `kind` the class name; see [engine-deviations.md](../engine-deviations.md) |
| `models.Card`, `models.CardNode`, `board.BoardComment` | `Card`, `CardNode`, `BoardComment` in `unlit/modules/workflow/domain/board.py` |
| `board.py`: `WRITE_LOCK` | the in-process layer of the harness's project lock (`ProcessLock`, [test_locks.md](test_locks.md)) |
| `board.py`: `run_brd`, `_run`, `BRD`, `show_argv`, `tree_argv`, `roots_argv`, `set_status_argv`, `comment_add_argv`, `comment_list_argv`, `_decode`, `_validated` | none: an in-process board has no argv, no process and no envelope |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_show_argv_is_a_list_of_plain_arguments:23` | left | | an in-process board has no argv |
| `test_tree_argv_is_a_list_of_plain_arguments:27` | left | | an in-process board has no argv |
| `test_set_status_argv_uses_brd_update_with_a_status_option:31` | left | | an in-process board has no argv |
| `test_every_builder_returns_a_list_of_strings:51` | left | | an in-process board has no argv |
| `test_shell_metacharacters_stay_inside_one_argv_element:57` | left | | an in-process board has no argv; the body reaching the board unchanged is `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` |
| `test_missing_brd_on_path_raises_board_error:71` | left | | an in-process board has no process |
| `test_non_zero_exit_with_no_stdout_reports_stderr_and_the_exit_code:82` | left | | an in-process board has no process |
| `test_run_returns_the_completed_process_on_success:96` | left | | an in-process board has no process |
| `test_run_invokes_brd_in_the_given_repo_dir:105` | reshaped | `U::test_every_operation_asks_the_board_in_the_resolved_directory` | the directory is the command's `cwd`, made real |
| `test_board_never_uses_a_shell:115` | left | | an in-process board has no argv |
| `test_decode_returns_the_data_of_an_ok_envelope:135` | left | | an in-process board has no envelope |
| `test_decode_raises_board_error_carrying_brds_own_message:148` | reshaped | `U::test_a_board_failure_becomes_a_board_error` | the message and error type are the `unlit` command line's for the same result, one row per variant |
| `test_decode_tolerates_an_error_envelope_without_a_message:163` | left | | an in-process board has no envelope |
| `test_non_json_stdout_raises_board_error_not_a_json_decode_error:178` | left | | an in-process board has no envelope |
| `test_json_that_is_not_an_envelope_raises_board_error:188` | left | | an in-process board has no envelope |
| `test_a_non_zero_exit_is_an_error_even_behind_an_ok_envelope:194` | left | | an in-process board has no envelope |
| `test_an_ok_envelope_with_no_data_raises_board_error:207` | left | | an in-process board has no envelope |
| `test_data_missing_a_required_field_raises_board_error:221` | left | | an in-process board has no payload to decode |
| `test_unknown_extra_fields_in_data_are_tolerated:229` | reshaped | `D::test_an_unknown_key_is_ignored` | the records still ignore unknown keys; the adapter builds them from the board's own values |
| `test_show_reads_a_card_from_a_real_board:277` | reshaped | `A::test_the_real_board[show returns the seeded card]` | the whole record is compared |
| `test_show_reports_a_top_level_card_with_no_parent:292` | reshaped | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | a top-level card's `parent_id` is `None` |
| `test_show_of_a_nonexistent_card_raises_board_error_with_brds_message:299` | reshaped | `A::test_the_real_board_refuses[show of an unknown card]` | no `exit_code`, no `argv` |
| `test_show_outside_a_brd_project_raises_board_error:309` | reshaped | `A::test_the_real_board_refuses_outside_a_project[show outside a project]` | the whole message is asserted |
| `test_tree_returns_the_root_node_not_a_list:323` | reshaped | `A::test_the_real_board[tree nests children in creation order]`, `U::test_a_board_answer_becomes_the_ports_record[tree answers the nodes nested in the board's order]` | |
| `test_tree_preserves_milestone_story_subtask_nesting:334` | reshaped | `A::test_the_real_board[tree nests children in creation order]` | |
| `test_tree_rooted_at_a_leaf_has_no_children:350` | reshaped | `A::test_the_real_board[tree nests children in creation order]` | the leaves' `children` are `[]` |
| `test_tree_does_not_re_sort_or_re_parent_what_brd_returned:359` | reshaped | `A::test_the_real_board[tree nests children in creation order]`, `U::test_a_board_answer_becomes_the_ports_record[tree answers the nodes nested in the board's order]` | the board's order, compared whole |
| `test_tree_requires_exactly_one_root:380` | reshaped | `U::test_a_board_failure_becomes_a_board_error[tree answered by no root]`, `U::test_a_board_failure_becomes_a_board_error[tree answered by two roots]` | a bare object cannot come back from an in-process board |
| `test_set_status_moves_the_status_and_a_later_show_sees_it:412` | reshaped | `A::test_the_real_board_records_writes[set_status is recorded and seen by a later show]` | |
| `test_set_status_is_idempotent:423` | reshaped | `A::test_the_real_board_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| `test_set_status_round_trips_through_the_model_types:439` | reshaped | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | |
| `test_set_status_of_a_nonexistent_card_raises_board_error:454` | reshaped | `A::test_the_real_board_refuses[set_status of an unknown card]` | no `exit_code`, no `argv` |
| `test_set_status_blocked_propagates_brds_own_rejection:469` | reshaped | `A::test_the_real_board_refuses[set_status to blocked]` | the whole message is asserted |
| `test_write_lock_is_reentrant:479` | reshaped | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself`, `U::test_nested_write_locks_ask_the_harness_twice_and_leave_both` | |
| `test_set_status_waits_for_the_board_write_lock:491` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `U::test_set_status_sends_the_update_while_holding_the_lock` | the holder is another process; no join timeout is compared |
| `test_reads_do_not_wait_for_the_board_write_lock:519` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `U::test_reads_and_comments_ask_for_no_lock` | |
| `test_a_lone_set_status_refuses_while_another_process_holds_the_board_lock:540` | reshaped | `U::test_a_lock_not_had_raises_a_board_lock_error_on_entry_holding_nothing`, `U::test_set_status_sends_nothing_when_the_lock_is_not_had`, `A::test_the_write_lock_is_the_projects_cross_process_board_lock` | the wired adapter takes no zero wait (Finding 5); a timeout is a `BoardLockError` |
| `test_brd_update_survives_concurrent_writers:572` | left | | it runs `brd update` from eight threads past `board.py`: the board module's own concurrency is phase 02's |
| `test_nothing_but_status_is_ever_written_to_the_board:620` | reshaped | `A::test_nothing_but_status_is_written` | the storage listing is not carried: the board's files are the board module's |
| `test_show_and_tree_carry_blocked_by_and_created_at_from_a_real_board:672` | reshaped | `A::test_the_real_board[show keeps the blocked_by ids]`, `A::test_the_real_board[blocked_by lists the ids ascending]`, `A::test_the_real_board[show returns the seeded card]`, `A::test_the_real_board[the tree shows the derived status]` | |
| `test_show_passes_status_and_blocked_by_through_after_the_blocker_is_done:710` | reshaped | `A::test_the_real_board[a card behind a finished blocker reads todo]` | |
| `test_roots_of_an_empty_board_is_an_empty_list:725` | reshaped | `A::test_the_real_board[roots of an empty board is empty]` | |
| `test_roots_returns_every_milestone_with_children_nested:731` | reshaped | `A::test_the_real_board[roots lists every top-level card with its children]` | |
| `test_roots_carries_a_cross_milestone_blocked_by_edge:762` | reshaped | `A::test_roots_carries_a_blocked_by_edge_across_top_level_cards` | |
| `test_census_from_a_real_board:783` | reshaped | `tests/acceptance/test_engine_commands.py::test_a_milestone_dry_run_orders_the_real_board_by_its_blockers`, `tests/modules/runs/application/logic/test_flatten_milestone.py::test_other_statuses_pass_through_unchanged` | over the real board, story and subtask order by `blocked_by`, derived `blocked` read as `todo`, a done subtask left out; a story's stored status, which a dry run prints nowhere, is the second test's; the `roots` part is the rows `:731` and `:762` |
| `test_roots_outside_a_brd_project_raises_board_error:842` | reshaped | `A::test_the_real_board_refuses_outside_a_project[roots outside a project]` | no `argv` |
| `test_roots_requires_a_list_of_roots:856` | left | | an in-process board has no payload to decode |
| `test_comment_add_returns_the_new_comments_id:890` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the default author is `unlit` |
| `test_comment_add_passes_an_explicit_author:903` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments`, `U::test_comment_add_sends_the_author_and_the_body_as_given` | |
| `test_comment_add_on_an_unknown_card_raises_board_error:914` | reshaped | `A::test_the_real_board_refuses[comment_add on an unknown card]` | no `exit_code`, no `argv` |
| `test_comment_add_of_a_blank_body_raises_brds_own_rejection:932` | reshaped | `A::test_the_real_board_refuses[a whitespace-only comment body]` | nothing is listed after |
| `test_comment_add_requires_an_object_with_a_string_id:946` | left | | an in-process board has no payload to decode |
| `test_comment_list_of_a_card_with_no_comments_is_empty:983` | reshaped | `A::test_the_real_board[comment_list of a card with no comments is empty]` | |
| `test_comment_list_returns_comments_oldest_first_with_their_authors:989` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the ids `comment_add` answered are the ids listed |
| `test_a_long_hostile_body_round_trips_exactly_through_stdin:1009` | reshaped | `A::test_a_comment_body_reaches_the_real_board_byte_for_byte[a long hostile body]`, `U::test_comment_add_sends_the_author_and_the_body_as_given` | no stdin: the body is a value; the file it names is never created |
| `test_comment_list_on_an_unknown_card_raises_board_error:1024` | reshaped | `A::test_the_real_board_refuses[comment_list of an unknown card]` | no `exit_code`, no `argv` |
| `test_comment_list_includes_comments_am_did_not_write:1034` | reshaped | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | the other author's comment is written by `unlit comment add --author reviewer` |
| `test_comment_add_does_not_deduplicate:1051` | reshaped | `A::test_the_same_comment_twice_is_two_comments` | |
| `test_comment_list_is_scoped_to_one_card:1065` | reshaped | `A::test_the_real_board[comment_list of a card with no comments is empty]` | the comment on the other card is not listed |
| `test_comment_list_requires_a_list_of_comments:1075` | left | | an in-process board has no payload to decode |
| `test_comment_list_rejects_an_item_that_is_not_a_comment:1095` | left | | an in-process board has no payload to decode |
| `test_roots_argv_is_brd_tree_with_no_id:1108` | left | | an in-process board has no argv; `roots` sends `ShowTree(dir, None)`, `U::test_every_operation_asks_the_board_in_the_resolved_directory` |
| `test_comment_add_argv_reads_the_body_from_stdin:1112` | left | | an in-process board has no argv |
| `test_comment_add_argv_has_no_way_to_carry_a_body:1125` | left | | an in-process board has no argv |
| `test_comment_list_argv_is_brd_comment_list_with_the_card_id:1134` | left | | an in-process board has no argv |
| `test_comment_argv_keeps_shell_metacharacters_inside_one_element:1143` | left | | an in-process board has no argv |
| `test_run_pipes_input_to_the_process_stdin:1157` | left | | an in-process board has no process and no stdin |
| `test_board_comment_is_a_frozen_plain_dataclass:1166` | reshaped | `D::test_a_comment_keeps_only_its_id_body_and_author` | `BoardComment` is a pydantic record; its fields are proved, its frozenness is not carried |
| `test_every_public_function_runs_brd_through_the_run_brd_seam:1202` | left | | an in-process board has no `run_brd` seam |
| `test_fake_board_answers_every_argv_like_real_brd_for_the_same_card_tree:1272` | reshaped | `A::test_the_real_board`, `A::test_the_real_board_refuses`, `A::test_the_real_board_records_writes` | there is no second board to compare: `## The contract on the real board` |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `U::test_a_board_answer_becomes_the_ports_record` | every success variant |
| added | `U::test_the_directory_is_resolved_at_each_call` | |
| added | `U::test_building_the_write_lock_asks_nothing` | |
| added | `U::test_the_write_lock_takes_the_board_lock_of_the_resolved_directory_on_entry` | the wait is passed as given, `None` and `0` included |
| added | `U::test_an_exception_in_the_body_propagates_and_leaves_the_lock_once` | |
| added | `U::test_set_status_leaves_the_lock_when_the_board_refuses` | |
| added | `E::test_a_board_lock_error_carries_its_message_and_kind_and_is_no_board_error` | |
| added | `A::test_show_of_an_issue_is_refused` | see Finding 3 |
| added | `A::test_the_working_directory_is_the_board_when_repo_dir_is_none` | the directory changes between two calls on one adapter |
| added | `A::test_a_later_show_sees_a_write_made_through_the_command_line` | nothing is cached |
| added | `A::test_the_real_board_refuses_outside_a_project[tree outside a project]` | |
| added | `A::test_the_real_board_refuses_outside_a_project[set_status outside a project]` | |
| added | `A::test_every_spelling_of_the_repository_is_one_lock` | |
| added | `A::test_the_lock_is_free_after_a_board_error_inside_it` | |
| added | `A::test_a_refused_write_changes_nothing` | |
| added | `A::test_writes_are_kept_in_call_order_across_kinds` | |
| added | `A::test_the_default_comment_author_is_unlit` | the app's own author is `osuser`, so only the adapter's default can give `unlit` |

## The contract on the real board

Each case of `BoardPort`'s contract, with the test that runs it on the real board.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| show returns the seeded card | real board | `A::test_the_real_board[show returns the seeded card]` | |
| show keeps the blocked_by ids | real board | `A::test_the_real_board[show keeps the blocked_by ids]` | |
| tree nests children in creation order | real board | `A::test_the_real_board[tree nests children in creation order]` | |
| a tree node carries no parent id | real board | `A::test_the_real_board[a tree node carries no parent id]` | |
| roots lists every top-level card with its children | real board | `A::test_the_real_board[roots lists every top-level card with its children]` | |
| roots of an empty board is empty | real board | `A::test_the_real_board[roots of an empty board is empty]` | |
| a card behind an unfinished blocker reads blocked | real board | `A::test_the_real_board[a card behind an unfinished blocker reads blocked]` | |
| a card under a blocked parent reads blocked | real board | `A::test_the_real_board[a card under a blocked parent reads blocked]` | |
| a card behind a finished blocker reads todo | real board | `A::test_the_real_board[a card behind a finished blocker reads todo]` | |
| a card behind a merged blocker reads todo | real board | `A::test_the_real_board[a card behind a merged blocker reads todo]` | |
| a card behind a canceled blocker reads todo | real board | `A::test_the_real_board[a card behind a canceled blocker reads todo]` | |
| a card behind an archived blocker reads todo | real board | `A::test_the_real_board[a card behind an archived blocker reads todo]` | |
| a card behind a blocker whose children are all released reads todo | real board | `A::test_the_real_board[a card behind a blocker whose children are all released reads todo]` | |
| a card behind a blocker with one child left reads blocked | real board | `A::test_the_real_board[a card behind a blocker with one child left reads blocked]` | |
| a stored status other than todo is kept behind an unfinished blocker | real board | `A::test_the_real_board[a stored status other than todo is kept behind an unfinished blocker]` | |
| the tree shows the derived status | real board | `A::test_the_real_board[the tree shows the derived status]` | |
| a parent blocked by its own child reads blocked | real board | `A::test_the_real_board[a parent blocked by its own child reads blocked]` | |
| a child under a parent blocked by it reads blocked | real board | `A::test_the_real_board[a child under a parent blocked by it reads blocked]` | |
| comment_list of a card with no comments is empty | real board | `A::test_the_real_board[comment_list of a card with no comments is empty]` | |
| blocked_by lists the ids ascending | real board | `A::test_the_real_board[blocked_by lists the ids ascending]` | the test blocks on the higher id first |
| show of an unknown card | real board | `A::test_the_real_board_refuses[show of an unknown card]` | |
| show of an empty card id | real board | `A::test_the_real_board_refuses[show of an empty card id]` | |
| tree of an unknown card | real board | `A::test_the_real_board_refuses[tree of an unknown card]` | |
| set_status of an unknown card | real board | `A::test_the_real_board_refuses[set_status of an unknown card]` | |
| set_status of an unknown card to blocked is refused for the card first | real board | `A::test_the_real_board_refuses[set_status of an unknown card to blocked is refused for the card first]` | |
| set_status to blocked | real board | `A::test_the_real_board_refuses[set_status to blocked]` | |
| comment_add on an unknown card | real board | `A::test_the_real_board_refuses[comment_add on an unknown card]` | |
| comment_add of an empty body on an unknown card is refused for the card first | real board | `A::test_the_real_board_refuses[comment_add of an empty body on an unknown card is refused for the card first]` | |
| an empty comment body | real board | `A::test_the_real_board_refuses[an empty comment body]` | |
| a whitespace-only comment body | real board | `A::test_the_real_board_refuses[a whitespace-only comment body]` | |
| comment_list of an unknown card | real board | `A::test_the_real_board_refuses[comment_list of an unknown card]` | |
| set_status to a status outside the board's vocabulary | real board | `A::test_the_real_board_refuses[set_status to a status outside the board's vocabulary]` | |
| set_status to a status of the vocabulary in another case | real board | `A::test_the_real_board_refuses[set_status to a status of the vocabulary in another case]` | |
| set_status is recorded and seen by a later show | real board | `A::test_the_real_board_records_writes[set_status is recorded and seen by a later show]` | read back from the board |
| set_status answers the card as it is after the write | real board | `A::test_the_real_board_records_writes[set_status answers the card as it is after the write]` | |
| set_status to the same value twice succeeds twice and is recorded twice | real board | `A::test_the_real_board_records_writes[set_status to the same value twice succeeds twice and is recorded twice]` | |
| set_status stores a status of the board's vocabulary | real board | `A::test_the_real_board_records_writes[set_status stores a status of the board's vocabulary]` | |
| set_status to todo behind an unfinished blocker answers blocked | real board | `A::test_the_real_board_records_writes[set_status to todo behind an unfinished blocker answers blocked]` | |
| a refused write changes nothing | real board | `A::test_a_refused_write_changes_nothing` | |
| comment_add answers a new id and lists after seeded comments | real board | `A::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` | |
| writes are kept in call order across kinds | real board | `A::test_writes_are_kept_in_call_order_across_kinds` | |
| a comment body reaches the board byte for byte | real board | `A::test_a_comment_body_reaches_the_real_board_byte_for_byte` | `am`'s long hostile body included |
| the default comment author is unlit | real board | `A::test_the_default_comment_author_is_unlit` | |
| outside a project | real board | `A::test_the_real_board_refuses_outside_a_project` | |
| show of an issue is refused | real board | `A::test_show_of_an_issue_is_refused` | |
| the working directory is the board when repo_dir is none | real board | `A::test_the_working_directory_is_the_board_when_repo_dir_is_none` | |
| a later show sees a write made through the command line | real board | `A::test_a_later_show_sees_a_write_made_through_the_command_line` | |
| nothing but status is written | real board | `A::test_nothing_but_status_is_written` | |
