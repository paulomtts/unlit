# Seam map: the `docs_commit` cases of the steps' recording

Source: cards `3429c885` and `9f7e3355`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 60 cases whose `call` is `docs_commit`. The `am` tests behind them are mapped in
[test_docs_commit.md](test_docs_commit.md).

Each replay holds the case folder `case` under the sandbox, over the real files and scratch of a wired program:
`<case>` is that folder, a `repo` step makes its folder, a `write` step writes its text, and a `card_details`
`$object` is a `types.SimpleNamespace`. A raised call is asserted by its class name and its whole message.

## Findings

1. **The real-repository cases are not replayed.** Each builds a real repository and records its final state, not
   the git calls the step made; each is proved in two halves, as its row says
   ([test_docs_commit.md, Finding 1](test_docs_commit.md#findings)). Milestone 5.

## Tests

Abbreviations: as in [test_docs_commit.md](test_docs_commit.md#tests).

`R::test_every_recorded_docs_commit_case_is_mapped` fails the gate when the recording's `docs_commit` cases change: 60
unique ids, exactly the union of the disjoint sets `PURE` (9), `REFUSED` (16), `RETURNED` (1), `CALLED` (4) and `REAL`
(30); every `PURE` case calls only `plan_hash` and `with_trailer`; every `REFUSED` case recorded no git call; every
`CALLED` case recorded its git calls.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `plan_hash_is_the_first_eight_hex_of_the_sha256` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_is_the_first_eight_hex_of_the_sha256]` |  |
| `plan_hash_has_the_shape_the_reducer_accepts` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_has_the_shape_the_reducer_accepts]` |  |
| `plan_hash_changes_when_one_byte_of_the_plan_changes` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_changes_when_one_byte_of_the_plan_changes]` |  |
| `trailer_rule_subject_only` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_only]` |  |
| `trailer_rule_subject_and_body` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_and_body]` |  |
| `trailer_rule_co_authored_block` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_co_authored_block]` |  |
| `trailer_rule_extra_trailing_newlines` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_extra_trailing_newlines]` |  |
| `trailer_rule_prose_with_a_colon` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_prose_with_a_colon]` |  |
| `trailer_rule_subject_that_looks_like_a_trailer` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_that_looks_like_a_trailer]` |  |
| `the_step_makes_one_commit_whose_subject_and_trailer_are_exact` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | real repositories (Finding 1); proved by the tests named |
| `the_returned_hash_is_the_hash_of_the_plan_file_on_disk` | replayed | `R::test_a_returned_case_answers_what_am_recorded[the_returned_hash_is_the_hash_of_the_plan_file_on_disk]` | the probes scripted on `main` |
| `only_the_two_declared_documents_are_committed` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[add of the two documents stages exactly them]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with pathspecs leaves an untracked and a modified file alone]` | real repositories (Finding 1); proved by the tests named |
| `an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | real repositories (Finding 1); proved by the tests named |
| `the_step_runs_no_forbidden_git_verb_documents_only` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_step_runs_no_forbidden_git_verb_documents_only]` | the probes on `main`; with `S::test_the_step_runs_no_forbidden_git_verb` |
| `the_step_runs_no_forbidden_git_verb_unstamped_drafts` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_step_runs_no_forbidden_git_verb_unstamped_drafts]` | the scratch path is `SCRATCH`, which `Scratched` (`tests/modules/workflow/application/services/docs_commit_answers.py`) hands to git in place of the real scratch file's ([engine-deviations.md](../engine-deviations.md)) |
| `a_second_call_commits_nothing_and_returns_the_same_hash` | left | `S::test_commit_documents[nothing staged and a branch commit carries the hash commits nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log lists the trailer line of a commit]` | real repositories (Finding 1); proved by the tests named |
| `a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash` | left | `S::test_a_plan_edited_between_runs_gets_its_own_commit` | real repositories (Finding 1); proved by the test named |
| `documents_committed_without_a_trailer_raise_instead_of_lying` | left | `S::test_commit_documents[nothing staged and only another hash on the branch raises untagged]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]` | real repositories (Finding 1); proved by the tests named |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides0` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides0]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides1` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides1]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides2` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides2]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides3` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides3]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides4` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides4]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides5` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides5]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides6` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides6]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides7` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides7]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides8` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides8]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides9` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides9]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides10` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides10]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides11` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides11]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides12` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides12]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides13` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides13]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides14` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides14]` |  |
| `a_document_path_resolving_outside_the_worktree_is_refused` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_document_path_resolving_outside_the_worktree_is_refused]` |  |
| `a_worktree_reached_through_a_symlink_still_works` | left | `DF::test_the_real_path_follows_a_symlink_and_undoes_dots`, `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]` | real repositories (Finding 1); proved by the tests named |
| `unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | left | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `S::test_commit_documents[drafts on the branch are backfilled before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers]` | real repositories (Finding 1); proved by the tests named |
| `a_branch_with_nothing_unstamped_is_left_exactly_as_it_was` | left | `B::test_backfill[a branch with nothing unstamped is left exactly as it was]` | real repositories (Finding 1); proved by the test named |
| `commits_below_the_first_unstamped_keep_their_shas` | left | `B::test_backfill[commits below the first unstamped keep their shas]` | real repositories (Finding 1); proved by the test named |
| `drafts_that_already_hold_the_documents_are_stamped_instead_of_raising` | left | `S::test_commit_documents[drafts that already hold the documents are stamped instead of raising]` | real repositories (Finding 1); proved by the test named |
| `the_backfill_leaves_index_and_worktree_as_they_were` | left | `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref to a commit of the same tree leaves the index and the worktree as they were]` | real repositories (Finding 1); proved by the test named |
| `a_second_call_after_a_backfill_is_a_no_op` | left | `S::test_a_second_call_after_a_backfill_is_a_no_op` | real repositories (Finding 1); proved by the test named |
| `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_backfill_moves_the_ref_once_and_records_it_in_the_reflog]` | the reflog: `G` `[update-ref with a message and the old tip moves the branch once and writes the reflog line]` |
| `a_malformed_plan_hash_does_not_count_as_stamped` | left | `B::test_backfill[a malformed plan hash does not count as stamped]` | real repositories (Finding 1); proved by the test named |
| `a_branch_moved_meanwhile_makes_the_update_ref_refuse` | left | `B::test_backfill[a branch moved meanwhile makes the update-ref refuse]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with an old tip the branch has moved from fails]` | real repositories (Finding 1); proved by the tests named |
| `a_merge_commit_in_range_leaves_the_branch_untouched` | left | `B::test_backfill[a merge in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of a range holding a merge prints a row with two parents]` | real repositories (Finding 1); proved by the tests named |
| `a_root_commit_in_range_leaves_the_branch_untouched` | left | `B::test_backfill[a root commit in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of an orphan branch prints a root row]` | real repositories (Finding 1); proved by the tests named |
| `an_unresolvable_base_leaves_the_branch_untouched` | left | `B::test_backfill[an unresolvable base leaves the branch untouched]` | real repositories (Finding 1); proved by the test named |
| `a_detached_head_leaves_the_branch_untouched` | left | `B::test_backfill[a detached head leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a detached head fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `commits_reachable_from_origin_base_are_never_rewritten` | left | `B::test_backfill[commits reachable from origin base are never rewritten]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents excluding origin main leaves out what origin holds]` | real repositories (Finding 1); proved by the tests named |
| `a_signed_commit_is_rewritten_unsigned` | left | `B::test_backfill[a signed commit is rewritten unsigned]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit of a signed commit prints its gpgsig header and continuation lines]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_are_hashed_but_not_committed_gitignore` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_are_hashed_but_not_committed_exclude` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document info exclude ignores exits 0]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_run_no_add_and_no_commit` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[ignored_documents_run_no_add_and_no_commit]` | the two check-ignores and the probes |
| `ignored_documents_still_get_their_drafts_backfilled` | left | `S::test_commit_documents[ignored documents still get their drafts backfilled]` | real repositories (Finding 1); proved by the test named |
| `ignored_documents_with_no_tagged_commit_do_not_raise` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | real repositories (Finding 1); proved by the test named |
| `ignored_documents_track_a_plan_edited_between_runs` | left | `S::test_ignored_documents_track_a_plan_edited_between_runs` | real repositories (Finding 1); proved by the test named |
| `only_one_ignored_document_raises_before_any_add_spec` | left | `S::test_commit_documents[only the spec ignored raises before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `only_one_ignored_document_raises_before_any_add_plan` | left | `S::test_commit_documents[only the plan ignored raises before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree follows the rule committed on main]` | real repositories (Finding 1); proved by the tests named |
| `a_task_worktree_commits_the_documents_only_when_git_tracks_them_tracked` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree with no rule fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
