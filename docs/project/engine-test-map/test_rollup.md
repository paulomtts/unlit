# Test map: `am` `tests/steps/test_rollup.py`

Source: `am` at `74cc2a0`, `tests/steps/test_rollup.py` (35 test functions). Card `6cd37fc7`.

## Findings

1. The cross-process exclusion of the board's write lock (another engine process holding it, one `flock` per
   resolved repository, the working directory when `repo_dir` is `None`) was proved by no test of card `6cd37fc7`: the
   rollup runs over `FakeBoardPort`, whose lock is one in-process `RLock`. The wired board's `write_lock` is the
   harness's cross-process project lock, proved over the real board module by the lock tests of `A`. The rollup itself
   runs over the real board of a wired program in `S` since card `f2bbad6f`, the lock read as the real project lock
   `board` of the repository. Closed by card `3f7d3404`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `steps/rollup.py`: `MAX_ANCESTRY_DEPTH`, `stored_status`, `rollup_status` | `unlit/modules/workflow/application/logic/rollup.py` |
| `steps/rollup.py`: `_HUMAN_TERMINAL`, `_is_human_terminal` | `HUMAN_TERMINAL_STATUSES`, `is_human_terminal` in `unlit/modules/workflow/application/logic/rollup.py`; public, since the service reads them |
| `census.py`: `FINISHED_STATUSES`, `OUT_OF_PLAY_STATUSES`, `is_finished`, `is_out_of_play` | the two sets in `unlit/modules/workflow/application/logic/rollup.py`; `workflow` may not import `runs`, so the rule holds its own |
| `steps/rollup.py`: `set_status(card, status, repo_dir=None)` | `RollupService(board).set_status(card, status, repo_dir=None)` in `unlit/modules/workflow/application/services/rollup.py`, over `BoardPort` |
| `board.py`: `show`, `tree`, `set_status`, `write_lock` | `BoardPort` in `unlit/modules/workflow/application/ports/board.py` |
| `board.py`: `BoardError` | `unlit/modules/workflow/domain/errors.py`, without `argv` and `exit_code`; see [engine-deviations.md](../engine-deviations.md) |
| `tests/steps/test_rollup.py`: `_Board`, `mem_board` | the real board of `wired(cards=...)` in `tests/modules/workflow/application/wired.py` |
| `tests/steps/test_rollup.py`: `_CountingRLock`, `_write_lock_held_by_another_thread` | `Watched` in `S` (the real board, each call noted with whether the real lock was held) and `lock_free(REPO, "board")` |

## Tests

Abbreviations: `S` is `tests/modules/workflow/application/services/test_rollup.py`; `L` is
`tests/modules/workflow/application/logic/test_rollup.py`; `A` is `tests/acceptance/test_workflow_board.py`; `U` is
`tests/modules/workflow/adapters/test_board_module_board.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_set_status_really_changes_the_card_on_the_board:83` | reshaped | `S::test_set_status_rolls_up[a card set in progress rolls its story and milestone to in progress]` | over the real board of a wired program |
| `test_a_second_identical_call_is_a_harmless_no_op:107` | reshaped | `S::test_set_status_rolls_up[a second identical call returns the same mapping and rolls nothing up]` | |
| `test_a_later_call_with_a_different_status_overwrites:118` | reshaped | `S::test_set_status_rolls_up[a later call with a different status overwrites]` | |
| `test_a_nonexistent_card_raises_board_error:129` | reshaped | `S::test_set_status_refuses[a nonexistent card raises the board's error and writes nothing]` | the message and `error_type` are asserted too |
| `test_an_empty_card_id_raises_board_error:135` | reshaped | `S::test_set_status_refuses[an empty card id raises the board's error and writes nothing]` | |
| `test_the_first_subtask_going_in_progress_starts_story_and_milestone:142` | reshaped | `S::test_set_status_rolls_up[the first subtask going in progress starts story and milestone]` | |
| `test_the_last_subtask_going_done_marks_story_and_milestone_done:159` | reshaped | `S::test_set_status_rolls_up[the last subtask going done marks story and milestone done, and again changes nothing]` | the starting statuses are seeded, not written |
| `test_a_stale_grandparent_is_repaired_past_a_correct_parent:189` | reshaped | `S::test_set_status_rolls_up[a stale grandparent is repaired past a correct parent]` | |
| `test_a_card_with_no_parent_rolls_nothing_up:207` | reshaped | `S::test_set_status_rolls_up[a card with no parent rolls nothing up]` | |
| `test_a_blocked_sibling_counts_as_todo_when_rolling_up:216` | reshaped | `S::test_set_status_rolls_up[a blocked sibling counts as todo]` | |
| `test_a_parent_reported_blocked_is_not_rewritten_to_todo:241` | reshaped | `S::test_set_status_rolls_up[a parent reported blocked is not rewritten and the card reports blocked]` | the returned status `blocked` is asserted too |
| `test_the_walk_is_capped_at_sixteen_ancestors:265` | reshaped | `S::test_set_status_rolls_up[a chain of exactly sixteen ancestors is walked whole]`, `S::test_set_status_refuses[a seventeenth ancestor raises after the card and sixteen ancestors are written]` | no longer a soak test: the chain is seeded in process; the depth error has no `argv` (see [engine-deviations.md](../engine-deviations.md)) |
| `test_the_whole_rollup_walk_runs_under_the_board_lock:306` | reshaped | `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | every call, `set_status` included, is asserted under the lock, in order |
| `test_the_card_write_and_whole_walk_are_one_critical_section:368` | reshaped | `S::test_a_rollup_that_writes_three_cards_takes_the_lock_once` | the lock asked once, in place of `_CountingRLock`; every call under it is proved by `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` |
| `test_a_failed_rollup_releases_the_board_lock:390` | reshaped | `S::test_the_lock_is_free_after_a_refused_rollup` | one row for the board's refusal, one for the depth guard |
| `test_rollup_reenters_a_board_lock_its_own_thread_already_holds:405` | reshaped | `S::test_a_rollup_inside_a_write_lock_its_thread_holds_completes` | on the test's own thread: a non-reentrant lock would hang, and no join timeout is used |
| `test_concurrent_rollups_reach_done:436` | reshaped | `S::test_concurrent_rollups_reach_done` | one iteration over the real board, eight threads behind a barrier, joined without a timeout |
| `test_a_rollup_waits_for_another_process_holding_the_board_lock:644` | reshaped | `A::test_set_status_waits_for_another_process_holding_the_lock_and_reads_do_not`, `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | the lock is proved on the adapter over the real board, the walk over the real board too ([test_board.md](test_board.md), Finding 2) |
| `test_a_nested_rollup_walk_runs_every_brd_call_under_one_flock:669` | reshaped | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself`, `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock` | the lock is proved on the adapter over the real board, the walk over the real board too ([test_board.md](test_board.md), Finding 2) |
| `test_a_board_lock_timeout_propagates_before_any_brd_call:696` | reshaped | `S::test_a_lock_error_propagates_before_any_board_call` | the real lock refuses (the thread holds the git lock: `LockOrderError`); the `BoardLockError` propagates and no board call is made |
| `test_a_failed_rollup_releases_the_board_flock:710` | reshaped | `A::test_the_lock_is_free_after_a_board_error_inside_it`, `S::test_the_lock_is_free_after_a_refused_rollup` | the lock is proved on the adapter over the real board, the walk over the real board too ([test_board.md](test_board.md), Finding 2) |
| `test_the_board_lock_is_one_per_resolved_repository_and_defaults_to_the_cwd:718` | reshaped | `A::test_every_spelling_of_the_repository_is_one_lock`, `U::test_every_operation_asks_the_board_in_the_resolved_directory`, `S::test_the_lock_is_taken_for_the_repo_dir_given` | the service passes `repo_dir` as given; the adapter makes it real, the working directory when `None` |
| `test_stored_status_flattens_blocked_to_todo:738` | reshaped | `L::test_stored_status` | a table |
| `test_rollup_status_is_none_without_children:745` | reshaped | `L::test_rollup_status[no children: nothing to write]` | |
| `test_rollup_status_is_todo_when_every_child_is_todo:749` | reshaped | `L::test_rollup_status[every child todo is todo]` | |
| `test_rollup_status_counts_blocked_children_as_todo:753` | reshaped | `L::test_rollup_status[a blocked child counts as todo]`, `L::test_rollup_status[a lone blocked child counts as todo]` | |
| `test_rollup_status_is_done_when_every_child_is_done:758` | reshaped | `L::test_rollup_status[every child done is done]` | |
| `test_rollup_status_is_in_progress_by_progress_not_least_advanced:762` | reshaped | `L::test_rollup_status[one done among todo is in progress]`, `L::test_rollup_status[one done beside a blocked child is in progress]`, `L::test_rollup_status[a child in progress is in progress]`, `L::test_rollup_status[a mix is in progress]` | |
| `test_rollup_status_accepts_a_generator:770` | reshaped | `L::test_rollup_status_accepts_a_generator` | |
| `test_rollup_status_counts_merged_children_as_done:777` | reshaped | `L::test_rollup_status[every child merged is done]`, `L::test_rollup_status[merged and done are done]`, `L::test_rollup_status[finished in any case is done]`, `L::test_rollup_status[merged beside todo is in progress]` | |
| `test_rollup_status_ignores_out_of_play_children:785` | reshaped | `L::test_rollup_status[a canceled child is ignored beside done]` and the fourteen rows after it, five per `canceled`, `archived`, `CANCELED` | |
| `test_rollup_status_writes_nothing_when_every_child_is_out_of_play:794` | reshaped | `L::test_rollup_status[every child canceled: nothing to write]`, `L::test_rollup_status[every child archived: nothing to write]` | |
| `test_set_status_never_overwrites_a_terminal_card:846` | reshaped | `S::test_set_status_rolls_up[a merged card is not written but its ancestors are rolled]`, `S::test_set_status_rolls_up[a canceled card is not written and its ancestors stay]`, `S::test_set_status_rolls_up[an archived card is not written and its ancestors stay]`, `L::test_is_human_terminal[MERGED is a person's]` | over the real board in place of `_Board`; the ancestors' statuses are asserted too; the board stores no `MERGED`, so the mixed case is proved on the rule |
| `test_rollup_never_overwrites_a_terminal_parent:855` | reshaped | `S::test_set_status_rolls_up[a merged parent is never written]`, `S::test_set_status_rolls_up[a canceled parent is never written]`, `S::test_set_status_rolls_up[an archived parent is never written]` | |
| `test_rollup_skips_canceled_siblings_and_treats_merged_as_done:864` | reshaped | `S::test_set_status_rolls_up[canceled and archived siblings are skipped and merged counts as done]` | |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `L::test_the_status_sets_and_the_depth_cap` | the constants |
| added | `L::test_is_human_terminal` | the predicate, `None` and mixed case included |
| added | `L::test_rollup_status[an upper-case TODO is not unstarted: in progress]` | carried as it is: only an exact `todo` is unstarted |
| added | `L::test_is_human_terminal[Canceled is a person's]` | a person's status in mixed case; the board stores no `Canceled`, so it is proved on the rule |
| added | `S::test_set_status_rolls_up[a parent whose children are all out of play is not written and the walk goes on]` | |
| added | `S::test_the_lock_is_taken_for_the_repo_dir_given` | |
| added | `S::test_every_board_call_of_a_rollup_is_given_the_repo_dir` | the service passes `repo_dir` as given to every board call |
