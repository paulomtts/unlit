# Test map: `am` `tests/steps/test_stale_base.py`

Source: `am` at `74cc2a0`, `tests/steps/test_stale_base.py`, which tests `src/agent_manager/steps/worktree.py`
(`fast_forward_base`) and `src/agent_manager/steps/docs_commit.py`. Cards `217474fe` and `9f7e3355`.

## Findings

1. **The stale base was proved in two halves, never on real git end to end.** Card runs in a clone one commit behind
   its origin now fast-forward a checked-out base and one checked out nowhere, and leave a base with local-only commits
   (checked out or not) and a dirty checkout alone, through the built app
   (`tests/scenario/test_bootstrap_stale_base.py::test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it`
   and its four neighbours). None, by design (the git tier still proves each command and the services their order).
2. **The repository lock is a port with a fake, and no adapter.** Both services hold `RepositoryLock`. The `harness`
   use case that holds a project lock across a block is `HoldProjectLock` (card `5c5fda84`), over one
   `ProcessLocks(settings.data_dir)` the bootstrap builds; no adapter implements `RepositoryLock` over it (name
   `git`), and nothing outside the tests builds the workflow controller. Milestone 5.
3. **A checked-out base is re-checked under the lock for cleanliness, not for its tip.** If another writer moves it
   between the ancestor check and the lock, `merge --ff-only` either refuses (`False`) or finds nothing to do, and the
   step then reports `True` without having moved it. No commit can be lost. Milestone 4, the maintainer's call.
4. **A card whose local base could not be fast-forwarded escalated at review.** The worktree was cut from
   `origin/<base>` while the coder's and the reviewer's briefs named `<base>`, so with a dirty or diverged local base
   behind origin the upstream commits counted as the card's, as in `am`; the docs commit likewise recreated a stale
   branch from a diverged local base and did nothing for a base only origin holds. Closed by one cut ref
   (`WorktreeService.cut_ref`) for the cut, the briefs and the docs commit, proved end to end by
   `tests/scenario/test_bootstrap_stale_base_review.py`; see
   [engine-deviations.md](../engine-deviations.md#a-card-is-measured-against-the-ref-it-was-cut-from).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `_ok` | `StaleBaseService`'s handling of a `GitError` as `False`, in `unlit/modules/workflow/application/services/stale_base_service.py` |
| `_checkout_of` | `checkout_of` in `unlit/modules/workflow/application/logic/worktree.py`, plus the service's `worktree list` |
| `fast_forward_base` | `StaleBaseService(git, lock).fast_forward_base` |
| `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` | the port `RepositoryLock` in `unlit/modules/workflow/application/ports/repository_lock.py` and its fake `FakeRepositoryLock`; the adapter over `harness`'s `HoldProjectLock` (name `git`) is milestone 5's (Finding 2) |
| `_git`, `_init`, `_commit`, `clone` | `git`, `identify`, `init_repo`, `commit`, `behind_origin` in `tests/git/modules/workflow/adapters/repos.py` |
| `_documents`, `_commit_documents`, `repo` | `write_documents`, `init_repo` in `tests/git/modules/workflow/adapters/repos.py`, and `S`'s table in `test_docs_commit_service.py` |

## Tests

Abbreviations: as in [test_worktree.md](test_worktree.md); `SB` is
`tests/modules/workflow/application/services/test_stale_base_service.py`; `PL` is
`tests/modules/workflow/application/ports/test_repository_lock.py`; `SR` is
`tests/modules/workflow/application/services/test_stale_base_replay.py`; `HL` is
`tests/modules/harness/adapters/test_process_lock.py`; `S` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`; `B` is
`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `DS` is
`tests/modules/workflow/application/services/test_docs_commit_service.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches:57` | reshaped | `SB::test_fast_forward_base[a checked-out clean base behind origin is merged ff-only]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge ff-only in a clean checkout moves main and its files to origin]`, `G::test_what_each_stale_base_command_does_to_a_repository[a worktree cut from origin main after the base moved has nothing on top of main]` | proved in two halves (Finding 1) |
| `test_a_base_that_is_not_checked_out_is_moved_by_update_ref:72` | reshaped | `SB::test_fast_forward_base[a base checked out nowhere is moved by update-ref]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[update-ref moves a base checked out nowhere]`, `G::test_what_each_stale_base_command_does_to_a_repository[worktree list holds main nowhere once the clone switched away]` | proved in two halves (Finding 1) |
| `test_a_base_with_local_only_commits_is_never_touched:83` | reshaped | `SB::test_fast_forward_base[local-only commits are never touched and no lock is taken]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]` | proved in two halves (Finding 1) |
| `test_a_dirty_checked_out_base_is_left_alone:94` | reshaped | `SB::test_fast_forward_base[a dirty checkout is left alone and the lock released]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[status in an edited checkout prints the edit]` | proved in two halves (Finding 1) |
| `test_without_the_flag_the_base_never_moves:107` | reshaped | `S::test_ensure[without fast forward no stale base command runs]` | the whole call list holds no stale-base command |
| `test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated:139` | reshaped | `B::test_retire_stale_branch[a branch holding only an older plan's commits is preserved and recreated]`, `DS::test_commit_documents[a stale branch is retired before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[reset hard to the base after preserving the tip keeps the tip at the stale ref]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the untracked documents prints nothing]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_branch_with_some_commits_of_this_plan_resumes_untouched:155` | reshaped | `B::test_retire_stale_branch[a branch with some commits of this plan resumes untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit prints the headers and the message verbatim]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_dirty_worktree_keeps_a_stale_branch_as_it_is:170` | reshaped | `B::test_retire_stale_branch[a dirty worktree keeps a stale branch as it is]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the documents prints another untracked file]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_stale_branch_is_recreated_on_the_fetched_base:184` | reshaped | `B::test_retire_stale_branch[a stale branch is recreated on the fetched base]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor of a base behind origin succeeds silently]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `SB::test_fast_forward_base[a base checked out in a linked worktree at a spaced path is merged there]` | `status` and `merge` run in that checkout |
| | added | `SB::test_fast_forward_base[an untracked file makes the checkout dirty]` | with `G::test_what_each_stale_base_command_does_to_a_repository[status with an untracked file prints it]` |
| | added | `SB::test_fast_forward_base[a status of a lone newline is clean]` |  |
| | added | `SB::test_fast_forward_base[a missing local branch is left alone after one call]` | origin is not probed |
| | added | `SB::test_fast_forward_base[a missing origin branch is left alone after two calls]` | with `G::test_what_each_stale_base_command_does_to_a_repository[rev-parse verify of a missing origin branch fails with no output]` |
| | added | `SB::test_fast_forward_base[local and origin at one commit run no merge-base and take no lock]` |  |
| | added | `SB::test_fast_forward_base[a refused compare-and-swap is no move and releases the lock]` | with `G::test_what_each_stale_base_command_does_to_a_repository[update-ref with a wrong old value is refused and main stays]` |
| | added | `SB::test_fast_forward_base[a refused ff-only merge is no move and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a failing rev-parse after its verify succeeded propagates]` | as that `GitError` object |
| | added | `SB::test_fast_forward_base[a failing worktree list under the lock propagates and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a failing status under the lock propagates and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a busy lock times out before any command under it]` |  |
| | added | `SB::test_fast_forward_base[an error other than a git failure from a probe propagates]` | not read as `False` |
| | added | `SB::test_the_stale_base_never_rewrites` | over every row's calls |
| | added | `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor reversed fails]` | the strict-ancestor direction |
| | added | `tests/modules/workflow/application/test_walk_task.py::test_the_coder_and_the_reviewer_measure_the_card_against_the_ref_it_was_cut_from` | Finding 4 |
| | added | `B::test_retire_stale_branch[a local base that left origin is not the new base]`, `B::test_retire_stale_branch[a stale branch on a base only origin holds is recreated on it]`, `B::test_backfill[a base only origin holds is stamped against it]` | Finding 4 |
