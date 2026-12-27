# F1: docs: the live board, stale documents and the note card

Card `dba86d7d`. Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the branch
`docs/live-board-spec` (read with `git show`), §3 (l.32-66), §4 (l.68-87), §5 (l.89-102), §6.5 (l.110). Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, Task F1 (l.268-277) and "Global constraints"
(l.19-37).

## 1. Goal

The project's documents describe what milestone 1 built: a board run that follows the board, a plan or checkpoint of
another card text that is not reused, and a note card that may end with no commit. The documents are written **from
the code on this branch**. Where the code and the parent design differ, the code wins (card description: "Written
from the code on this branch, not from the spec").

Known differences the docs must follow, not the design:

- A path in `Output: note <path>` that starts with `/` or has a `..` segment is not a declaration at all
  (`unlit/modules/workflow/application/logic/note_card.py:19-38`); the design only says "relative and inside the
  worktree" (design §5, l.95).
- The done comment line is `note: <absolute path>`, the worktree joined with the declared path
  (`unlit/modules/workflow/application/services/walk_service.py:106-108`,
  `unlit/modules/runs/application/logic/comments.py`, the `note:` line).
- A dirty tree blocks first in both review gates, whatever the card declares
  (`unlit/modules/workflow/application/logic/gates.py`, `review_gate` and `review_commits_gate` docstrings).

## 2. What changes (no code, no test)

Five files, all under `README.md` and `docs/project/`. Nothing under `unlit/`, `tests/` or `tests/recordings/`
changes.

### 2.1 `README.md`, section `## Runs` (l.660)

R1. **Edit the bullet "A board run adopts a milestone that is already running"** (l.695-700). Its last sentence ("Any
other live run that holds a claim of the board still refuses the whole board.") must say that this holds **at launch
only**. After launch, at a re-read, a foreign claim sets that one milestone aside, and it is judged again at every
pick (`BoardPreflightService.reread`, `_judged_claims`, `board_preflight_service.py:99-165`).

R2. **Add a bullet or subsection "A board run follows the board"** in the Runs section, before `### The shape a run
accepts` (l.725). It states, in plain short sentences:

- **When it re-reads.** At each pick: at launch; right after a milestone run or an adopted wait ends; and every
  minute (`BLOCKER_POLL_SECONDS`, 60) while a milestone runs (`live_board_service.py`, design §2).
- **What it takes.** A new open milestone that passes every launch check joins and starts once its blockers are met.
  A milestone that is canceled, archived or no longer open and was not started drops out with its edges. A
  `blocked_by` change on a milestone not started takes effect at the next pick. A blocker marked `merged` moves a
  dependent not started to the base branch. A started milestone is never changed or interrupted: it keeps the prefix
  and base it started with (design §3 table, l.37-43).
- **The set-aside rule.** A milestone that fails one per-milestone check (its shape, a blocked story, a blank or
  clashing prefix, two blockers to stack on, an open blocker outside the board, a foreign live claim) is set aside
  alone: the others go on, a milestone that waits on it keeps waiting, and it is judged again at every pick. The
  reason is recorded once per distinct text (design §3, l.45-48; `reread`, `LiveBoardService`).
- **The freeze.** Only an unreadable board or a cycle between milestones freezes the whole board. The last good plan
  stays; the reason is recorded once per distinct text (design §3, l.50-51).
- **The end.** With nothing running, the loop re-reads once; when nothing can start it ends. Each milestone not
  started is `blocked`, with `blocked_by`, or with `reason` when it is set aside or the board is frozen (design §3,
  l.59-61).
- **Records.** The report gets `changes`: a list of `{change, milestone_id, detail}`, `change` one of `joined`,
  `dropped`, `edges`, `base`, `set_aside`, `frozen` (`milestone_id` `""` for `frozen`). `joined`, `base` and
  `set_aside` also add one comment by `unlit` on the milestone card, so `unlit show <milestone>` shows it. Joined
  milestones come after the launch ones (design §3, l.63-66).
- **Adoption at a pick.** A milestone whose own run went live in another process is adopted and waited for, not
  started; a claim held by its own milestone run at dispatch is an adoption, not an escalation (design §3, l.53-57;
  `test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`).

R3. **Card text a run reads.** Next to R2 (in Runs, or in `### Cards`, l.444, with a link from Runs), state:

- A plan or checkpoint saved for another card text is not reused. A plan signed with a card-text digest (the line
  `<!-- task-pipeline: card-text <8 hex> -->`, the first 8 hex digits of the SHA-256 of title, NUL, description) is
  kept only when the digest matches, or when it has no such line; any other plan or spec of the card under
  `docs/superpowers/` is deleted on a fresh walk, and the deletions go into the one documents commit. A checkpoint
  saved for another title or description is dropped, the walk starts fresh, and the run records a warning
  `stale_checkpoint_dropped` (design §4; `plan_check.py:60-85`, `plan_check_service.py:27-88`,
  `docs_commit_service.py`, `lane_service.py` `_unless_stale`).
- The line `Output: note <path>`: one description line, a relative path inside the worktree. A card that declares
  it may end with no commit when the note exists, is not empty and the tree is clean; the run warns
  `note card: no commit, note at <path>` and the done comment names the note (`note: <absolute path>`). A missing or
  empty note blocks at `implement`; a dirty tree blocks; a card with commits is judged as any card. The note stays in
  the card's worktree (design §5; `note_card.py`, `gates.py`, `comments.py`).

### 2.2 `docs/project/board-contract.md`

C1. A new section `## 8. The note line`, in the style of `## 7. The Plan-Key trailer` (l.114-123): the line is a
convention of the run engine, not a board field. The exact rule, from `note_card.note_path`: a description line that,
stripped, is in full the case-sensitive `Output: note`, one or more spaces, and a path of non-whitespace characters;
exactly one such line names the note (none or several: no note); a path that starts with `/` or has a `..` segment is
no note.

C2. A section (`## 9.`) on the `unlit` comments on a milestone card: author `unlit`, written by a board run through
`comment_add`, one per change, never retried (a `BoardError` from `comment_add` is dropped; §3 says `comment_add` is
not safe to repeat). The three texts, verbatim from `board_change_comment.py`:

- `joined`: `unlit: this milestone joined the running board run.`
- `base`: `unlit: the board run moved this milestone's base: <old> -> <new>.`
- `set_aside`: `unlit: the board run set this milestone aside: <reason>` then a new line and
  `It is judged again at every pick.`

The body is at most `comments.CAP` characters; only the detail is cut, ending with `comments.ELLIPSIS`.

### 2.3 `docs/project/engine-deviations.md`

Post-M11 form, as the last two sections (l.2059 on): `## Title`, then `- **`am`.**`, `- **`unlit`.**`,
`- **Differs from.**` (states "No recording" and names the `unlit` pins as `path::test`, later ones of the same file as
`::test`), `- **Commit.**` (sha and subject). No `- **Milestone 5.**` line.

D1. **Edit "A board run adopts a milestone whose own run is live"** (l.2078). Its last `unlit` sentence (l.2092-2093)
must say the refusal of the whole board holds at launch (`preflight`) only. At a re-read (`reread`, `_judged_claims`)
a foreign claim sets that one milestone aside and it is judged again at each pick; started milestones are left out
of the claim check; a `ClaimedError` at dispatch whose holder is the milestone's own milestone run is an adoption of
that run. Add to its pins these tests of §4, as `path::test`: `test_board_preflight_service.py::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
`::test_a_reread_adopts_a_milestone_whose_own_run_went_live`, `::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`
(same file), and `test_live_board_service.py::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`,
`::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside` (same file). Add the commits (`fc1658ea`, `258344b3`).

D2. **New "A board run re-reads the board at each pick".** `am`: `run_board` reads the board once. `unlit`:
`LiveBoardService`, `board_plan_diff`, `BoardPreflightService.reread`, `board_change_comment`, the rules of §2.1 R2.
Pins: the tests of A1 to A8 (§4). Commits: `cd38da85`, `aca4b9ea`, `e8f410cb`, `5e8d29d8`, `e4afd5f1`, `3daeb995`,
`91cae00c`, `0c01cb6a`, `b5c6543f`, `fc1658ea`, `72db6319`, `f229cd8c`, `258344b3`, `0034d6fd`, `92c5fdab`.

D3. **New "A plan or checkpoint of another card text is not reused".** `am`: a plan with the validated marker, or a
saved checkpoint, is reused whatever the card says now. `unlit`: §2.1 R3 first bullet. Pins: the tests of D1 to D4.
Commits: `27e36c6b`, `cd3ec6f9`, `98e1ce8c`, `3adbd67f`, `91a761e5`, `c7f205b5`, `c1151be7`, `52407992`, `16106c11`,
`06a31b82`, `c5f403cd`.

D4. **New "A card that shows its note may end with no commit".** `am`: zero commits always block at `implement`
("implementation produced nothing to ship"). `unlit`: §2.1 R3 second bullet. Pins: the tests of E1 and E2. Commits:
`b63c1929`, `dbc8c0b2`, `1c711e68`, `62bc2819`, `c7658440`, `020c39c6`, `c16f767f`.

Every sha and subject is copied from `git log --oneline dev..HEAD`; the writer checks each one there.

### 2.4 `docs/project/engine-test-map/`

M1. A new file `live_board.md`, shaped as `planning.md`: a short lead (no `am` source, so no `Source:` line and every
row `added`; it names the tests of the live-board milestone 1, plan Stories A, D, E), `## Findings` with exactly
`None. Nothing in this map is open.`, then `## Added`, header `| verdict | `unlit` test | what they pin |`, one row
per test file, each row naming every test of §4 for that file as `tests/...py::name`.

M2. `README.md` of the map: one bullet beside the `planning.md` bullet (l.13) that says `live_board.md` has no `am`
source either and maps its tests as `added` rows only.

## 3. Error paths and traps

- A test name that does not exist fails `test_map_rows_name_real_tests.py`. The parent plan names tests that were
  never written (for example `test_a_note_card_with_its_note_and_no_commit_ends_done_with_a_warning`); cite only the
  names in §4, checked with `grep -n 'def test_' <file>` before each row.
- A `## Findings` entry that does not end with a closing statement fails `test_findings_name_their_closing.py`; the
  entry-less `None. Nothing in this map is open.` passes.
- Do not cite the scratch spec or plan paths of the cards (`docs/superpowers/...`) in the documents.

## 4. The tests the documents name (all exist on this branch)

- A1 `tests/modules/runs/application/logic/test_board_plan_diff.py::test_board_plan_diff`
- A2, A3 `tests/modules/runs/application/services/test_board_preflight_service.py`: `test_a_reread_holds_a_milestone_added_since`,
  `test_a_reread_drops_a_milestone_canceled_since`,
  `test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged`,
  `test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit`,
  `test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`,
  `test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`,
  `test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`,
  `test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
  `test_a_reread_adopts_a_milestone_whose_own_run_went_live`,
  `test_a_reread_keeps_the_adopted_run_of_a_started_milestone`, `test_a_reread_writes_nothing`,
  `test_a_misshapen_new_milestone_is_set_aside_and_the_others_join`,
  `test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone`,
  `test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside`,
  `test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone`,
  `test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`,
  `test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`, `test_a_cycle_between_milestones_still_raises`,
  `test_an_unreadable_board_still_raises`,
  `test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`,
  `test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it`
- A4 to A8 `tests/modules/runs/application/services/test_live_board_service.py`:
  `test_a_milestone_added_while_another_runs_joins_and_runs`,
  `test_a_not_started_milestone_canceled_meanwhile_is_never_run`,
  `test_a_started_milestone_canceled_on_the_board_keeps_its_entry`,
  `test_a_blocker_set_aside_by_the_reread_holds_its_dependent`,
  `test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done`,
  `test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked`,
  `test_the_reread_runs_off_the_loop_while_a_milestone_runs`, `test_a_started_milestone_is_dispatched_once`,
  `test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick`,
  `test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick`,
  `test_a_base_exception_ends_the_loop_and_propagates`,
  `test_a_new_milestone_blocked_by_a_running_one_starts_after_it`,
  `test_an_edge_removed_meanwhile_lets_the_milestone_start`,
  `test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch`,
  `test_every_milestone_shares_one_semaphore`,
  `test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch`,
  `test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs`,
  `test_an_edge_added_meanwhile_holds_the_dependent_back`,
  `test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`,
  `test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked`,
  `test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`,
  `test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs`,
  `test_a_set_aside_is_recorded_once_and_commented_on_its_card`,
  `test_a_milestone_repaired_meanwhile_joins_at_the_next_pick`,
  `test_a_foreign_claim_at_a_reread_sets_one_milestone_aside`,
  `test_a_comment_the_board_refuses_is_dropped_and_the_change_kept`,
  `test_a_pick_writes_its_comments_before_it_starts_a_milestone`,
  `test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry`,
  `test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once`,
  `test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason`,
  `test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started`,
  `test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run`,
  `test_a_milestone_adopted_at_launch_is_waited_for_not_started`
- A7 `tests/modules/runs/application/logic/test_board_change_comment.py::test_board_change_comment`
- A8 `tests/modules/runs/application/services/test_board_run_service.py`:
  `test_the_live_payload_lists_the_changes_and_the_joined_milestone_last`,
  `test_engine_without_a_prefix_reader_is_the_fixed_engine`, `test_run_takes_a_milestone_added_while_the_board_runs`;
  `tests/modules/runs/application/services/test_detach_board_service.py::test_a_detached_board_run_is_live`
- D1 `tests/modules/workflow/application/logic/test_plan_check.py`: `test_card_text_digest`,
  `test_a_mapping_and_an_object_give_the_same_digest`, `test_card_text_of`, `test_is_current`,
  `test_the_suffix_with_a_digest_adds_the_card_text_line_once`, `test_the_suffix_with_a_digest_is_applied_once`,
  `test_a_digest_that_is_not_eight_lowercase_hex_is_refused`
- D2 `tests/modules/workflow/application/services/test_plan_check_service.py`:
  `test_mark_validated_writes_the_card_text_line_once`, `test_a_plan_signed_for_another_text_is_discarded_with_its_spec`,
  `test_a_draft_never_validated_is_discarded`, `test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit`,
  `test_a_plan_signed_before_the_digest_is_kept`, `test_only_this_cards_documents_are_removed`,
  `test_without_a_worktree_nothing_is_removed`,
  `test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found`,
  `test_an_unreadable_plan_is_discarded`, `test_a_worktree_with_no_documents_folders_answers_not_found`,
  `test_a_folder_named_like_a_plan_is_left_alone`, `test_a_bad_card_id_raises_before_anything_is_removed`,
  `test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds`;
  `tests/modules/workflow/adapters/test_disk_files.py`: `test_remove_deletes_a_file`,
  `test_remove_of_a_missing_file_raises`
- D3 `tests/modules/workflow/application/services/test_docs_commit_service.py`:
  `test_discarded_tracked_documents_are_deleted_in_the_documents_commit`,
  `test_a_discarded_path_the_reset_removed_is_skipped`, `test_without_discarded_paths_the_commit_is_as_before`,
  `test_ignored_documents_leave_the_discarded_paths_alone`,
  `test_an_index_check_that_fails_propagates_before_any_add`;
  `tests/modules/workflow/application/services/test_stale_documents.py`:
  `test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review`,
  `test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit`;
  `tests/modules/workflow/application/services/test_task_declared.py`: `test_the_task_digest_did_not_change`,
  `test_docs_commit_takes_discarded_from_the_plan_check_result`
- D4 `tests/modules/runs/application/logic/test_checkpoint_card_text.py`: `test_checkpoint_card_text`,
  `test_stale_fields`; `tests/modules/runs/application/services/test_lane_service.py`:
  `test_a_checkpoint_saved_for_another_description_is_not_continued`,
  `test_a_resume_starts_a_reworded_card_afresh_and_records_why`,
  `test_a_checkpoint_of_the_same_text_is_continued_as_before`,
  `test_a_checkpoint_that_holds_no_card_is_continued_as_before`
- E1 `tests/modules/workflow/application/logic/test_note_card.py::test_note_path`;
  `tests/modules/workflow/application/logic/test_gates.py::test_the_note_rule_in_both_review_gates`
- E2 `tests/modules/workflow/application/services/test_agent_runner.py`:
  `test_the_review_gates_get_the_note_read_in_the_worktree`,
  `test_an_unreadable_note_reads_as_missing_and_nothing_raises`,
  `test_adopting_a_recorded_review_reads_the_note_again`;
  `tests/modules/workflow/application/services/test_walk_service.py::test_the_summary_names_the_declared_note`;
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_names_the_note_after_the_commits`;
  `tests/modules/runs/application/services/test_card_run_service.py`: `test_a_card_run_judges_the_declared_note`,
  `test_the_done_comment_of_a_note_card_names_the_note`,
  `test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done`

## 5. The tests that prove this card

This card adds no test (it changes no behavior). Two existing meta-tests in the architecture tier prove the documents,
because they read `docs/project/engine-test-map/` mechanically on every gate:

| Test | Tier | Why this tier | What it proves here |
|---|---|---|---|
| `tests/architecture/test_map_rows_name_real_tests.py` | architecture | it checks the repository's documents against its test files, not behavior | every row of `live_board.md` names a test function that exists |
| `tests/architecture/test_findings_name_their_closing.py` | architecture | same | the `## Findings` of `live_board.md` is closed |

Command in steps: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`,
then `uv run ruff check` and `uv run xarch check --strict`. The verify step runs the full gate. The rest (README,
board contract, deviations) has no mechanical check: the reviewer compares each sentence with the code cited in §2.

No existing test pins a contract this card changes (CARRY RULE: none to update).

## 6. Out of scope

- Any code or test change; `tests/recordings/`.
- Phase 2 (design §8): changes inside a running milestone, Stories B and C, Task F2.
- Release, tag, version bump, reinstall, push.
- The parent design and plan files on `docs/live-board-spec`; they stay as they are.

## 7. Hand-off to the planner

Plan format: the `writing-plans` methodology of the brief. Suggested tasks, each ending with the two meta-tests,
`uv run ruff check`, `uv run xarch check --strict` and a commit carrying the `Plan-Hash` trailer:

1. `docs/project/engine-test-map/live_board.md` and the map `README.md` bullet (§2.4); run the two meta-tests.
2. `docs/project/engine-deviations.md`: D1 edit, then D2, D3, D4 (§2.3); verify each sha with `git log`.
3. `docs/project/board-contract.md`: sections 8 and 9 (§2.2).
4. `README.md`: R1, R2, R3 (§2.1).

Global constraints inherited (parent plan l.19-37): no `#` comments in `unlit/` or `tests/` (no file there changes);
temporary files only through `tmp_path` or `tempfile`; never edit `tests/recordings/`; at most about ten files (this
card: five); the plan step runs only file reads and `git`; no step runs the whole suite.
