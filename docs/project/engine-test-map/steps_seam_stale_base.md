# Seam map: the `stale_base` cases of the steps' recording

Source: cards `217474fe` and `9f7e3355`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 9 cases whose `call` is `stale_base`. The `am` tests behind them are mapped in
[test_stale_base.md](test_stale_base.md).

## Findings

1. **The real-git cases are not replayed.** Each case builds real repositories (a bare origin, a seed, a clone) and
   records their final state, not the git calls, so the step cannot be replayed over `FakeGitPort`. The four `ensure`
   cases that fast-forward are driven over real repositories by `tests/scenario/test_bootstrap_stale_base.py`
   ([test_stale_base.md, Finding 1](test_stale_base.md#findings)); `without_the_flag_the_base_never_moves` and the four
   document-commit cases stay proved as their rows say. None, by design (the recording stays as `am` made it).

## Tests

Abbreviations: as in [test_worktree.md](test_worktree.md); `SB` is
`tests/modules/workflow/application/services/test_stale_base_service.py`; `SR` is
`tests/modules/workflow/application/services/test_stale_base_replay.py`; `S` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`; `B` is
`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `DS` is
`tests/modules/workflow/application/services/test_docs_commit_service.py`.

`SR::test_every_recorded_stale_base_case_is_mapped` fails the gate when the recording's `stale_base` cases change: 9
unique ids, exactly the 5 whose last call is `ensure` and the 4 whose last call is `commit_documents`, and of the 5
exactly the 2 that recorded `base_fast_forwarded`.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | left | `SB::test_fast_forward_base[a checked-out clean base behind origin is merged ff-only]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge ff-only in a clean checkout moves main and its files to origin]`, `G::test_what_each_stale_base_command_does_to_a_repository[a worktree cut from origin main after the base moved has nothing on top of main]`, `tests/scenario/test_bootstrap_stale_base.py::test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it` | real repositories (Finding 1); proved by the tests named |
| `a_base_that_is_not_checked_out_is_moved_by_update_ref` | left | `SB::test_fast_forward_base[a base checked out nowhere is moved by update-ref]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[update-ref moves a base checked out nowhere]`, `tests/scenario/test_bootstrap_stale_base.py::test_a_stale_base_that_is_not_checked_out_is_moved` | real repositories (Finding 1); proved by the tests named |
| `a_base_with_local_only_commits_is_never_touched` | left | `SB::test_fast_forward_base[local-only commits are never touched and no lock is taken]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]`, `tests/scenario/test_bootstrap_stale_base.py::test_a_base_with_local_only_commits_is_never_touched` | real repositories (Finding 1); proved by the tests named |
| `a_dirty_checked_out_base_is_left_alone` | left | `SB::test_fast_forward_base[a dirty checkout is left alone and the lock released]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[status in an edited checkout prints the edit]`, `tests/scenario/test_bootstrap_stale_base.py::test_a_dirty_checked_out_base_is_left_alone` | real repositories (Finding 1); proved by the tests named |
| `without_the_flag_the_base_never_moves` | left | `S::test_ensure[without fast forward no stale base command runs]` | real repositories (Finding 1); proved by the test named |
| `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | left | `B::test_retire_stale_branch[a branch holding only an older plan's commits is preserved and recreated]`, `DS::test_commit_documents[a stale branch is retired before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[reset hard to the base after preserving the tip keeps the tip at the stale ref]` | real repositories (Finding 1); proved by the tests named; the recorded ref is `refs/am/stale/` (deviation) |
| `a_branch_with_some_commits_of_this_plan_resumes_untouched` | left | `B::test_retire_stale_branch[a branch with some commits of this plan resumes untouched]` | real repositories (Finding 1); proved by the test named |
| `a_dirty_worktree_keeps_a_stale_branch_as_it_is` | left | `B::test_retire_stale_branch[a dirty worktree keeps a stale branch as it is]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the documents prints another untracked file]` | real repositories (Finding 1); proved by the tests named |
| `a_stale_branch_is_recreated_on_the_fetched_base` | left | `B::test_retire_stale_branch[a stale branch is recreated on the fetched base]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor of a base behind origin succeeds silently]` | real repositories (Finding 1); proved by the tests named; the recorded ref is `refs/am/stale/` (deviation) |
