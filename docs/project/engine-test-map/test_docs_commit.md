# Test map: `am` `tests/steps/test_docs_commit.py`

Source: `am` at `74cc2a0`, `tests/steps/test_docs_commit.py`, which tests `src/agent_manager/steps/docs_commit.py`.
Cards `3429c885` and `9f7e3355`.

## Findings

1. **The step is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `DocsCommitService` and `DocsBackfillService` are services, so no tier runs it over the real `GitCli`. `G` proves what each command
   the step issues does to a real repository; `S` and `B` prove that the services issue the right commands, with the right
   arguments, in the right order, for every state, over `FakeGitPort` and the real files of a wired program. The
   symlinked worktree is proved by `DF` (the real path follows the link) and by `S` and `U` (containment is decided on
   the real paths). Milestone 5.
2. **A commit whose raw object is not UTF-8 text** made `cat-file`'s decoding raise `UnicodeDecodeError` out of the
   step, as in `am`. It no longer does: git's output is decoded with surrogate escapes and the rebuilt commit is
   written back byte for byte, pinned on real git by
   `tests/git/modules/workflow/adapters/test_git_cli.py::test_a_commit_in_another_encoding_comes_back_as_the_bytes_it_was`
   and through the step by `tests/modules/workflow/application/services/test_docs_backfill_service.py::test_backfill`.
   Closed by the deviation in
   [engine-deviations.md](../engine-deviations.md#output-that-is-not-utf-8-is-carried-as-surrogate-escapes).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `_HASH_LENGTH`, `plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `_TRAILER_LINE`, `_PARAGRAPH_BREAK`, `with_trailer` | `unlit/modules/workflow/application/logic/docs_commit.py` |
| `UntaggedDocumentsError`, `PartlyIgnoredDocumentsError` | `unlit/modules/workflow/domain/errors.py` |
| `_branch_carries` | `branch_carries` in `logic/docs_commit.py`, plus `DocsCommitService`'s `git log` (a failing log reads as `""`) |
| `_is_ignored` | `DocsCommitService`'s `check-ignore` (exit 1 is `False`, any other `GitError` propagates) |
| `_required_relative_path`, `_required_worktree`, `_required_title`, `_required_base_branch` | `required_relative_path`, `required_worktree` with `not_a_worktree`, `required_title`, `required_base_branch` in `logic/docs_commit.py`, plus the service's `Files.is_folder` |
| `_inside` | `required_inside` in `logic/docs_commit.py`, plus `Files.real_path` |
| `_document_paths` | `DocsCommitService.commit_documents`, with `missing_document` and `Files.is_file` |
| `commit_documents` | `DocsCommitService(git, files, backfill).commit_documents` in `unlit/modules/workflow/application/services/docs_commit_service.py` |
| `git_runner=`, `run_git` | the `GitPort` given to `DocsCommitService` |
| `_recorder`, `_exploding_runner` | `FakeGitPort.calls`, and a `FakeGitPort` with no answer |
| `FakeCard` | `types.SimpleNamespace` |
| `_git`, `repo`, `_write_documents`, `_ignore_documents` | `git`, `init_repo`, `write_documents`, `ignore_documents` in `tests/git/modules/workflow/adapters/repos.py` |
| `_run`, `_commit_count`, `_message` | `S`'s table, and `G`'s observers |
| `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit` | `is_stamped`, `split_commit`, `_SIGNATURE_HEADERS`, `rebuild_commit` in `logic/docs_commit.py` |
| `_resolves`, `_git_ok` | `DocsBackfillService`'s handling of a `GitError` as "no" |
| `_preserved` | `DocsCommitService`'s fourth key, `preserved_ref` |
| `_backfill`, `_retire_stale_branch` | `DocsBackfillService(git, scratch, clock).backfill` / `.retire_stale_branch` in `unlit/modules/workflow/application/services/docs_backfill_service.py` |
| the `tempfile` folder | the port `Scratch`, its fake `FakeScratch` and its adapter `TempScratch` |
| `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`, `_commit_file`, `_drafts_scenario`, `_identity` | `docs_commit_answers.py`'s builders, and `repos.py`'s `commit_object` and `drafts` |
| `_rev`, `_range`, `_digest` | `G`'s observers and `B`'s literal shas |

## Tests

Abbreviations: `U` is `tests/modules/workflow/application/logic/test_docs_commit.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`; `F` is `tests/modules/workflow/application/ports/test_files.py`; `DF` is
`tests/modules/workflow/adapters/test_disk_files.py`; `S` is
`tests/modules/workflow/application/services/test_docs_commit_service.py`; `R` is
`tests/modules/workflow/application/services/test_docs_commit_replay.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`; `B` is
`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `SC` is
`tests/modules/workflow/application/ports/test_scratch.py`; `TS` is
`tests/modules/workflow/adapters/test_temp_scratch.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_plan_hash_is_the_first_eight_hex_of_the_sha256:24` | moved | `U::test_plan_hash_is_the_first_eight_hex_of_the_sha256` | the recorded hash, literal |
| `test_plan_hash_has_the_shape_the_reducer_accepts:29` | moved | `U::test_plan_hash_has_the_shape_the_reducer_accepts` | through `gates.is_plan_hash` |
| `test_plan_hash_changes_when_one_byte_of_the_plan_changes:36` | moved | `U::test_plan_hash_changes_when_one_byte_of_the_plan_changes` |  |
| `test_trailer_rule:81` | reshaped | `U::test_trailer_rule[subject-only]`, `U::test_trailer_rule[subject-and-body]`, `U::test_trailer_rule[co-authored-block]`, `U::test_trailer_rule[extra-trailing-newlines]`, `U::test_trailer_rule[prose-with-a-colon]`, `U::test_trailer_rule[subject-that-looks-like-a-trailer]` | three more rows: see Added |
| `test_the_step_makes_one_commit_whose_subject_and_trailer_are_exact:267` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | proved in two halves (Finding 1) |
| `test_the_returned_hash_is_the_hash_of_the_plan_file_on_disk:279` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `R::test_a_returned_case_answers_what_am_recorded[the_returned_hash_is_the_hash_of_the_plan_file_on_disk]` | the whole result |
| `test_only_the_two_declared_documents_are_committed:289` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[add of the two documents stages exactly them]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with pathspecs leaves an untracked and a modified file alone]` | proved in two halves (Finding 1) |
| `test_an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit:305` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | proved in two halves (Finding 1) |
| `test_the_step_runs_no_forbidden_git_verb:322` | reshaped | `S::test_the_step_runs_no_forbidden_git_verb` | both parameters: `[drafts on the branch are backfilled before the documents are committed]` is `unstamped_drafts` |
| `test_a_second_call_commits_nothing_and_returns_the_same_hash:362` | reshaped | `S::test_commit_documents[nothing staged and a branch commit carries the hash commits nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log lists the trailer line of a commit]` | proved in two halves (Finding 1) |
| `test_a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash:375` | reshaped | `S::test_a_plan_edited_between_runs_gets_its_own_commit`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of staged documents names both]` | proved in two halves (Finding 1) |
| `test_documents_committed_without_a_trailer_raise_instead_of_lying:393` | reshaped | `S::test_commit_documents[nothing staged and only another hash on the branch raises untagged]`, `E::test_untagged_documents_carry_the_hash_and_both_paths`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]` | proved in two halves (Finding 1) |
| `test_a_bad_argument_raises_value_error_before_any_git_runs:454` | reshaped | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absent plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absent spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[empty spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absolute spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absolute plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[relative worktree]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[missing worktree]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none card]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank title]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[spec escaping by dot-dot]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[empty base]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank base]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none base]` | whole messages, no git call, no file read |
| `test_a_document_path_resolving_outside_the_worktree_is_refused:471` | reshaped | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[outside through an existing file]` | the whole message names the given and the resolved path |
| `test_a_worktree_reached_through_a_symlink_still_works:493` | left | `DF::test_the_real_path_follows_a_symlink_and_undoes_dots`, `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]`, `U::test_containment[a root reached through a link keeps the real candidate]` | proved in halves, never through a real symlinked worktree (Finding 1) |
| `test_unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched:508` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `S::test_commit_documents[drafts on the branch are backfilled before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit prints the headers and the message verbatim]` | proved in two halves (Finding 1) |
| `test_a_branch_with_nothing_unstamped_is_left_exactly_as_it_was:558` | reshaped | `B::test_backfill[a branch with nothing unstamped is left exactly as it was]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list reverse topo-order parents lists them oldest first]` | proved in two halves (Finding 1) |
| `test_commits_below_the_first_unstamped_keep_their_shas:574` | reshaped | `B::test_backfill[commits below the first unstamped keep their shas]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list reverse topo-order parents lists them oldest first]` | proved in two halves (Finding 1) |
| `test_drafts_that_already_hold_the_documents_are_stamped_instead_of_raising:588` | reshaped | `S::test_commit_documents[drafts that already hold the documents are stamped instead of raising]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with a message and the old tip moves the branch once and writes the reflog line]` | proved in two halves (Finding 1) |
| `test_the_backfill_leaves_index_and_worktree_as_they_were:612` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref to a commit of the same tree leaves the index and the worktree as they were]` | proved in two halves (Finding 1); the backfill's calls hold no reset and no checkout |
| `test_a_second_call_after_a_backfill_is_a_no_op:637` | reshaped | `S::test_a_second_call_after_a_backfill_is_a_no_op` | proved in two halves (Finding 1) |
| `test_the_backfill_moves_the_ref_once_and_records_it_in_the_reflog:653` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with a message and the old tip moves the branch once and writes the reflog line]` | proved in two halves (Finding 1) |
| `test_a_malformed_plan_hash_does_not_count_as_stamped:673` | reshaped | `B::test_backfill[a malformed plan hash does not count as stamped]`, `U::test_whether_a_message_is_stamped[a malformed hash]` | proved in two halves (Finding 1) |
| `test_a_branch_moved_meanwhile_makes_the_update_ref_refuse:690` | reshaped | `B::test_backfill[a branch moved meanwhile makes the update-ref refuse]`, `S::test_commit_documents[a refused backfill update-ref propagates before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with an old tip the branch has moved from fails]` | proved in two halves (Finding 1) |
| `test_a_merge_commit_in_range_leaves_the_branch_untouched:714` | reshaped | `B::test_backfill[a merge in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of a range holding a merge prints a row with two parents]` | proved in two halves (Finding 1) |
| `test_a_root_commit_in_range_leaves_the_branch_untouched:732` | reshaped | `B::test_backfill[a root commit in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of an orphan branch prints a root row]` | proved in two halves (Finding 1) |
| `test_an_unresolvable_base_leaves_the_branch_untouched:743` | reshaped | `B::test_backfill[an unresolvable base leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-parse verify quiet of a base that does not exist fails with exit 1]` | proved in two halves (Finding 1) |
| `test_a_detached_head_leaves_the_branch_untouched:754` | reshaped | `B::test_backfill[a detached head leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a detached head fails with exit 1]` | proved in two halves (Finding 1) |
| `test_commits_reachable_from_origin_base_are_never_rewritten:768` | reshaped | `B::test_backfill[commits reachable from origin base are never rewritten]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents excluding origin main leaves out what origin holds]` | proved in two halves (Finding 1) |
| `test_a_signed_commit_is_rewritten_unsigned:787` | reshaped | `B::test_backfill[a signed commit is rewritten unsigned]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit of a signed commit prints its gpgsig header and continuation lines]` | proved in two halves (Finding 1) |
| `test_ignored_documents_are_hashed_but_not_committed:840` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document info exclude ignores exits 0]` | both parameters; proved in two halves (Finding 1) |
| `test_ignored_documents_run_no_add_and_no_commit:860` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | no `add` and no `commit`; the calls are the two check-ignores and the probes |
| `test_ignored_documents_still_get_their_drafts_backfilled:873` | reshaped | `S::test_commit_documents[ignored documents still get their drafts backfilled]` | proved in two halves (Finding 1) |
| `test_ignored_documents_with_no_tagged_commit_do_not_raise:891` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | no `git log` runs when both are ignored |
| `test_ignored_documents_track_a_plan_edited_between_runs:904` | reshaped | `S::test_ignored_documents_track_a_plan_edited_between_runs` |  |
| `test_only_one_ignored_document_raises_before_any_add:921` | reshaped | `S::test_commit_documents[only the spec ignored raises before any add]`, `S::test_commit_documents[only the plan ignored raises before any add]`, `E::test_partly_ignored_documents_name_both_paths`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | both parameters; proved in two halves (Finding 1) |
| `test_a_task_worktree_commits_the_documents_only_when_git_tracks_them:949` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree follows the rule committed on main]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree with no rule fails with exit 1]` | both parameters; proved in two halves (Finding 1) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `U::test_plan_hash_of_bytes_that_are_not_utf8` | the plan's bytes are hashed, never decoded |
| | added | `U::test_the_subject_and_the_trailer_are_frozen` |  |
| | added | `U::test_trailer_rule[a-last-paragraph-with-one-prose-line-is-not-a-trailer-block]`, `U::test_trailer_rule[a-whitespace-only-line-splits-paragraphs]`, `U::test_trailer_rule[an-empty-message]` |  |
| | added | `U::test_a_bad_argument_is_refused`, `U::test_a_good_argument_is_kept`, `U::test_not_a_worktree_names_the_value`, `U::test_containment`, `U::test_missing_document_names_the_phase`, `U::test_whether_a_log_carries_the_trailer` | each rule alone, whole messages |
| | added | `E::test_untagged_documents_carry_the_hash_and_both_paths`, `E::test_partly_ignored_documents_name_both_paths` | keyword-only, whole `str()` |
| | added | `F::test_the_fake_reads_bytes_untouched`, `F::test_the_fake_refuses_bytes`, `F::test_the_fake_says_whether_a_path_is_a_file`, `F::test_the_fake_real_path_undoes_dots`, `F::test_the_fake_records_every_question` |  |
| | added | `DF::test_bytes_are_read_as_they_are`, `DF::test_reading_bytes_of_a_missing_path_or_a_folder_raises`, `DF::test_whether_a_path_is_a_file`, `DF::test_the_real_path_follows_a_symlink_and_undoes_dots` |  |
| | added | `S::test_commit_documents[the hash as part of a longer log line does not count]` | whole-line equality |
| | added | `S::test_commit_documents[a log that fails reads as no tagged commit]` |  |
| | added | `S::test_commit_documents[a check-ignore failing otherwise propagates]`, `S::test_commit_documents[git that cannot start propagates]` | never read as tracked |
| | added | `S::test_commit_documents[a failing add propagates]`, `S::test_commit_documents[a failing commit propagates]` | as that `GitError` object |
| | added | `S::test_commit_documents[padded arguments reach git stripped]`, `S::test_commit_documents[path objects are accepted]`, `S::test_commit_documents[a padded title is kept in the subject]` |  |
| | added | `S::test_commit_documents[a plan that is not utf8 is hashed]` |  |
| | added | `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]` | git gets the worktree as given |
| | added | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[a worktree that is a file]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[the worktree is checked first]` |  |
| | added | `S::test_a_plan_unreadable_raises_before_any_git_runs` |  |
| | added | `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a tracked document under an ignore rule fails with exit 1]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore outside a repository fails with exit 128]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log of a repository with no commit fails]` | the failures the service reads |
| | added | `U::test_whether_a_message_is_stamped`, `U::test_a_raw_commit_splits_at_its_first_blank_line`, `U::test_a_rebuilt_commit`, `U::test_a_linear_range`, `U::test_the_excluded_range`, `U::test_the_stale_ref_names_the_branch_the_tip_and_the_time`, `U::test_the_backfill_reflog_message` | each rule alone, whole values |
| | added | `SC::test_the_fake_holds_the_content_and_releases_it`, `SC::test_the_fake_releases_when_the_block_raises`, `SC::test_the_fake_journals_into_a_given_list` |  |
| | added | `TS::test_the_file_holds_exactly_the_content`, `TS::test_the_file_is_alone_in_a_folder_named_for_unlit`, `TS::test_the_folder_is_removed_after_the_block`, `TS::test_the_folder_is_removed_when_the_block_raises`, `TS::test_two_holdings_never_share_a_folder`, `TS::test_without_a_parent_the_folder_is_in_the_system_temporary_folder` | real files in `tmp_path` |
| | added | `B::test_backfill[an empty range writes nothing]`, `B::test_backfill[a failing hash-object propagates and its scratch file is released]`, `B::test_each_scratch_file_is_released_before_the_next_is_held` |  |
| | added | `B::test_retire_stale_branch[a local base that left origin is not the new base]`, `B::test_retire_stale_branch[an unstamped commit keeps the branch for the backfill]`, `B::test_retire_stale_branch[a malformed hash keeps the branch]`, `B::test_retire_stale_branch[this plan's hash inside a longer line does not keep the branch]`, `B::test_retire_stale_branch[an empty range retires nothing]`, `B::test_retire_stale_branch[a merge in range retires nothing]`, `B::test_retire_stale_branch[an unresolvable base retires nothing]`, `B::test_retire_stale_branch[a detached head retires nothing]`, `B::test_retire_stale_branch[a head outside refs/heads retires nothing]`, `B::test_retire_stale_branch[a failing reset propagates after the tip is preserved]`, `B::test_retire_stale_branch[a status of a lone newline is clean]`, `B::test_retire_stale_branch[a failing preserve propagates before any reset]` |  |
| | added | `S::test_commit_documents[a stale branch is retired before the documents are committed]` | the fourth key, `preserved_ref` |
| | added | `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a branch prints its ref]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents lists the task commits newest first with their parent]` | the retirement's listing |
