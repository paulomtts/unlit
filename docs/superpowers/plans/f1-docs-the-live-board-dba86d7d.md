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

---

# F1: docs: the live board, stale documents and the note card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The project's documents (`README.md`, `docs/project/board-contract.md`, `docs/project/engine-deviations.md`,
`docs/project/engine-test-map/`) describe what live-board milestone 1 built: a board run that follows the board, a
plan or checkpoint of another card text that is not reused, and a note card that may end with no commit.

**Architecture:** Documentation only, five files. Every sentence is written from the code on this branch (the spec
above, §1, lists where the code and the parent design differ; the code wins). The engine test map file is checked
mechanically by two architecture meta-tests; the other four files are checked by the reviewer against the code each
task cites.

**Tech Stack:** Markdown; `uv run pytest` for the two meta-tests in `tests/architecture/`; `uv run ruff check`;
`uv run xarch check --strict`; `git`.

**Spec:** `docs/superpowers/specs/f1-docs-the-live-board-dba86d7d.md` (prepended above).

## Global Constraints

- Nothing under `unlit/`, `tests/` or `tests/recordings/` changes. The recordings in `tests/recordings/` are never
  edited.
- Five files change, all under `README.md` and `docs/project/`: `README.md`, `docs/project/board-contract.md`,
  `docs/project/engine-deviations.md`, `docs/project/engine-test-map/live_board.md` (new),
  `docs/project/engine-test-map/README.md`.
- Temporary files only through `tmp_path` or `tempfile`; never write scratch files to `/tmp` or `/dev/shm` by name.
- Never loosen the profile, a guard, a gate or an existing test.
- No step runs the whole suite (`uv run pytest -q -n 4` is the workflow's verify step, not yours). Each task runs only
  `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`,
  `uv run ruff check` and `uv run xarch check --strict`.
- Do not cite the scratch spec or plan paths of the cards (`docs/superpowers/...`) in the documents.
- Cite only the test names of the spec §4; every one exists on this branch (the planner checked each with
  `grep -n 'def test_' <file>`).
- Every sha and subject cited is copied from `git log --oneline dev..HEAD`.
- Post-M11 deviation form: `## Title`, then `- **`am`.**`, `- **`unlit`.**`, `- **Differs from.**`, `- **Commit.**`.
  No `- **Milestone 5.**` line.
- Every commit carries the `Plan-Hash` trailer of this card's documents commit. Get it once per task with:

  ```bash
  HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' --grep='^docs: add spec and plan for F1:' | head -n1)
  echo "$HASH"
  ```

  Expected: one non-empty hex hash. If it is empty, stop and escalate: the documents commit is missing.
- Never use `pkill`, `killall` or `kill` with a pattern. Stop a stuck command with `timeout`.

## Review Focus

1. **A reader takes the README's set-aside list as complete.** The list must name every per-milestone refusal of
   `BoardPreflightService.reread` (a misshapen milestone, a story held back by an open card outside the milestone, a
   blank or clashing prefix of its own or of a blocker, two blockers to stack on, a foreign live claim); Task 4 Step 4
   checks each one against `board_preflight_service.py:99-165` with a grep.
2. **A reader writes `Output: note /abs/path` or `Output: note ../x` and expects a note card.** The README and the
   board contract must both say that such a line is no declaration at all (the card is then an ordinary card and zero
   commits block as `implement` always did). Task 3 Step 4 and Task 4 Step 4 grep for that sentence.
3. **A reader expects the done comment to show the path as written.** The line is `note: <absolute path>`, the
   worktree joined with the declared path; Task 4 Step 4 greps for it.
4. **A reader expects a dirty tree on a note card to pass because the note is present.** The README must say a dirty
   tree blocks first whatever the card declares; Task 4 Step 4 greps for it.
5. **A reader expects a plan without the validated marker but with a matching digest to be kept.** `is_current` needs
   the marker too, so an unvalidated draft is deleted; the README says so and Task 4 Step 4 greps for "never
   validated".

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `docs/project/engine-test-map/live_board.md` | create | maps every test of the live-board milestone 1 as an `added` row |
| `docs/project/engine-test-map/README.md` | modify, l.13-14 | one bullet saying `live_board.md` has no `am` source |
| `docs/project/engine-deviations.md` | modify l.2091-2110, append three sections | the adoption deviation at a re-read; three new deviations |
| `docs/project/board-contract.md` | append sections 8 and 9 | the note line convention; the `unlit` comments on a milestone card |
| `README.md` | modify l.699, insert two subsections before l.725 | the user-facing rules of the live board, card text, and the note card |

---

### Task 1: The engine test map: `live_board.md` and its README bullet

**Files:**
- Create: `docs/project/engine-test-map/live_board.md`
- Modify: `docs/project/engine-test-map/README.md:13-14`
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing, unchanged)

**Interfaces:**
- Consumes: the test names of the spec §4.
- Produces: `docs/project/engine-test-map/live_board.md`, linked as `live_board.md` from the map's README. No later
  task links to it.

- [ ] **Step 1: Confirm the file does not exist yet**

Run: `test -e docs/project/engine-test-map/live_board.md && echo EXISTS || echo ABSENT`
Expected: `ABSENT`

- [ ] **Step 2: Run the two meta-tests as the baseline**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all pass (the baseline is green; the new file must keep it green).

- [ ] **Step 3: Create `docs/project/engine-test-map/live_board.md` with exactly this content**

Each table row is one line (long lines are expected, as in `planning.md`).

````markdown
# Test map: live board

The live board of milestone 1 (a board run that follows the board, a plan or checkpoint of another card text that is
not reused, and a note card that may end with no commit) has no `am` source, so this page has no `Source:` line and
every row is `added`. The rows name the tests of plan Stories A, D and E, one row per test file.

## Findings

None. Nothing in this map is open.

## Added

| verdict | `unlit` test | what they pin |
|---|---|---|
| added | `tests/modules/runs/application/logic/test_board_plan_diff.py::test_board_plan_diff` | `board_plan_diff` lists the board-level changes between two board plans: `joined`, `edges`, `base` (detail `<old> -> <new>`), then `dropped`; a started milestone gives nothing |
| added | `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_holds_a_milestone_added_since`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_drops_a_milestone_canceled_since`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_adopts_a_milestone_whose_own_run_went_live`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_keeps_the_adopted_run_of_a_started_milestone`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_writes_nothing`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_misshapen_new_milestone_is_set_aside_and_the_others_join`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_cycle_between_milestones_still_raises`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_an_unreadable_board_still_raises`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`, `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it` | `BoardPreflightService.reread`: a milestone added since joins, one canceled since drops out, a dependent of a `merged` blocker moves to the base branch; a started milestone keeps its prefix and base, is not judged again and is left out of the claim check; a milestone whose own run went live is adopted; a misshapen milestone, an open outside blocker, a clashing prefix, two blockers to stack on and a foreign claim each set one milestone aside while the others join; a cycle and an unreadable board still raise; a re-read writes nothing |
| added | `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_added_while_another_runs_joins_and_runs`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_not_started_milestone_canceled_meanwhile_is_never_run`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_started_milestone_canceled_on_the_board_keeps_its_entry`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_blocker_set_aside_by_the_reread_holds_its_dependent`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done`, `tests/modules/runs/application/services/test_live_board_service.py::test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked`, `tests/modules/runs/application/services/test_live_board_service.py::test_the_reread_runs_off_the_loop_while_a_milestone_runs`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_started_milestone_is_dispatched_once`, `tests/modules/runs/application/services/test_live_board_service.py::test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_base_exception_ends_the_loop_and_propagates`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_new_milestone_blocked_by_a_running_one_starts_after_it`, `tests/modules/runs/application/services/test_live_board_service.py::test_an_edge_removed_meanwhile_lets_the_milestone_start`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch`, `tests/modules/runs/application/services/test_live_board_service.py::test_every_milestone_shares_one_semaphore`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs`, `tests/modules/runs/application/services/test_live_board_service.py::test_an_edge_added_meanwhile_holds_the_dependent_back`, `tests/modules/runs/application/services/test_live_board_service.py::test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_set_aside_is_recorded_once_and_commented_on_its_card`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_repaired_meanwhile_joins_at_the_next_pick`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_comment_the_board_refuses_is_dropped_and_the_change_kept`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_pick_writes_its_comments_before_it_starts_a_milestone`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry`, `tests/modules/runs/application/services/test_live_board_service.py::test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run`, `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_adopted_at_launch_is_waited_for_not_started` | `LiveBoardService`: a pick re-reads the board off the loop, at launch, when a run ends and every `BLOCKER_POLL_SECONDS` while one runs; a milestone added meanwhile joins and runs, one canceled before it started is never run, a started one is never interrupted; edges and bases are taken at each pick; one semaphore for all; a set-aside is recorded once and commented on its card; an unreadable board freezes the plan and is recorded once; a claim by the milestone's own run at dispatch, or its own live run at a re-read, is an adoption; with nothing running and nothing to start the loop ends `blocked` |
| added | `tests/modules/runs/application/logic/test_board_change_comment.py::test_board_change_comment` | `board_change_comment` words the `joined`, `base` and `set_aside` comments, cuts only the detail to `CAP` characters with `ELLIPSIS`, and gives `None` for any other change |
| added | `tests/modules/runs/application/services/test_board_run_service.py::test_the_live_payload_lists_the_changes_and_the_joined_milestone_last`, `tests/modules/runs/application/services/test_board_run_service.py::test_engine_without_a_prefix_reader_is_the_fixed_engine`, `tests/modules/runs/application/services/test_board_run_service.py::test_run_takes_a_milestone_added_while_the_board_runs` | the board report carries `changes` and lists a joined milestone after the launch ones; a board run without a prefix reader is the fixed engine; `run` takes a milestone added while the board runs |
| added | `tests/modules/runs/application/services/test_detach_board_service.py::test_a_detached_board_run_is_live` | a detached board run runs the live loop |
| added | `tests/modules/workflow/application/logic/test_plan_check.py::test_card_text_digest`, `tests/modules/workflow/application/logic/test_plan_check.py::test_a_mapping_and_an_object_give_the_same_digest`, `tests/modules/workflow/application/logic/test_plan_check.py::test_card_text_of`, `tests/modules/workflow/application/logic/test_plan_check.py::test_is_current`, `tests/modules/workflow/application/logic/test_plan_check.py::test_the_suffix_with_a_digest_adds_the_card_text_line_once`, `tests/modules/workflow/application/logic/test_plan_check.py::test_the_suffix_with_a_digest_is_applied_once`, `tests/modules/workflow/application/logic/test_plan_check.py::test_a_digest_that_is_not_eight_lowercase_hex_is_refused` | the card-text digest (the first 8 hex digits of the SHA-256 of title, NUL, description), the `card-text` line read back, `is_current`, and the suffix that signs a plan for a digest once |
| added | `tests/modules/workflow/application/services/test_plan_check_service.py::test_mark_validated_writes_the_card_text_line_once`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_plan_signed_for_another_text_is_discarded_with_its_spec`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_draft_never_validated_is_discarded`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_plan_signed_before_the_digest_is_kept`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_only_this_cards_documents_are_removed`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_without_a_worktree_nothing_is_removed`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_an_unreadable_plan_is_discarded`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_worktree_with_no_documents_folders_answers_not_found`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_folder_named_like_a_plan_is_left_alone`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_a_bad_card_id_raises_before_anything_is_removed`, `tests/modules/workflow/application/services/test_plan_check_service.py::test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds` | `mark_validated` writes the card-text line once; on a fresh walk `find_validated_plan` keeps a plan signed for this text or signed before the digest, and deletes a plan signed for another text, a draft never validated and an unreadable plan, with the card's specs; only this card's documents go, and nothing without a worktree |
| added | `tests/modules/workflow/adapters/test_disk_files.py::test_remove_deletes_a_file`, `tests/modules/workflow/adapters/test_disk_files.py::test_remove_of_a_missing_file_raises` | `Files.remove` deletes a file and raises for a missing one |
| added | `tests/modules/workflow/application/services/test_docs_commit_service.py::test_discarded_tracked_documents_are_deleted_in_the_documents_commit`, `tests/modules/workflow/application/services/test_docs_commit_service.py::test_a_discarded_path_the_reset_removed_is_skipped`, `tests/modules/workflow/application/services/test_docs_commit_service.py::test_without_discarded_paths_the_commit_is_as_before`, `tests/modules/workflow/application/services/test_docs_commit_service.py::test_ignored_documents_leave_the_discarded_paths_alone`, `tests/modules/workflow/application/services/test_docs_commit_service.py::test_an_index_check_that_fails_propagates_before_any_add` | the documents commit stages the deletions `plan_check` discarded, skips one the reset removed and leaves them alone when git ignores the documents; with none it is as before |
| added | `tests/modules/workflow/application/services/test_stale_documents.py::test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review`, `tests/modules/workflow/application/services/test_stale_documents.py::test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit` | on the real git, a stale plan or spec of an earlier attempt is deleted by the documents commit and the tree is clean at review |
| added | `tests/modules/workflow/application/services/test_task_declared.py::test_the_task_digest_did_not_change`, `tests/modules/workflow/application/services/test_task_declared.py::test_docs_commit_takes_discarded_from_the_plan_check_result` | the `task` flow's digest did not change, and `docs_commit` takes `discarded` from the `plan_check` answer |
| added | `tests/modules/runs/application/logic/test_checkpoint_card_text.py::test_checkpoint_card_text`, `tests/modules/runs/application/logic/test_checkpoint_card_text.py::test_stale_fields` | the title and description a saved checkpoint holds, and the fields that differ from the card now |
| added | `tests/modules/runs/application/services/test_lane_service.py::test_a_checkpoint_saved_for_another_description_is_not_continued`, `tests/modules/runs/application/services/test_lane_service.py::test_a_resume_starts_a_reworded_card_afresh_and_records_why`, `tests/modules/runs/application/services/test_lane_service.py::test_a_checkpoint_of_the_same_text_is_continued_as_before`, `tests/modules/runs/application/services/test_lane_service.py::test_a_checkpoint_that_holds_no_card_is_continued_as_before` | a checkpoint saved for another title or description is not continued and a `stale_checkpoint_dropped` warning is recorded; one of the same text, or one that holds no card, is continued as before |
| added | `tests/modules/workflow/application/logic/test_note_card.py::test_note_path` | `note_path` reads the one `Output: note <path>` line; none or several lines, an absolute path or a `..` segment is no note |
| added | `tests/modules/workflow/application/logic/test_gates.py::test_the_note_rule_in_both_review_gates` | both review gates: a dirty tree blocks first; zero commits with a present note warn `note card: no commit, note at <path>`; a missing or empty note blocks at `implement`; commits are judged as for any card |
| added | `tests/modules/workflow/application/services/test_agent_runner.py::test_the_review_gates_get_the_note_read_in_the_worktree`, `tests/modules/workflow/application/services/test_agent_runner.py::test_an_unreadable_note_reads_as_missing_and_nothing_raises`, `tests/modules/workflow/application/services/test_agent_runner.py::test_adopting_a_recorded_review_reads_the_note_again` | the review gates get the declared note, read in the worktree; an unreadable note reads as missing and nothing raises; adopting a recorded review reads the note again |
| added | `tests/modules/workflow/application/services/test_walk_service.py::test_the_summary_names_the_declared_note` | the walk's results name the declared note as `<worktree>/<path>` |
| added | `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_names_the_note_after_the_commits` | the done comment's `note: <path>` line comes after the commits |
| added | `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_judges_the_declared_note`, `tests/modules/runs/application/services/test_card_run_service.py::test_the_done_comment_of_a_note_card_names_the_note`, `tests/modules/runs/application/services/test_card_run_service.py::test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done` | a card run judges the declared note, its done comment names the note, and an ignored note is still in the worktree after the card is done |
````

- [ ] **Step 4: Add the README bullet**

In `docs/project/engine-test-map/README.md`, replace these two lines (l.13-14):

```markdown
- **planning.md.** The module `planning` has no `am` source: [planning.md](planning.md) has no `Source:` line and
  maps its tests as `added` rows only.
```

with:

```markdown
- **planning.md.** The module `planning` has no `am` source: [planning.md](planning.md) has no `Source:` line and
  maps its tests as `added` rows only.
- **live_board.md.** The live board of milestone 1 has no `am` source either: [live_board.md](live_board.md) has no
  `Source:` line and maps its tests as `added` rows only.
```

- [ ] **Step 5: Run the two meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all pass, with more tests collected than in Step 2 (the meta-tests are parametrized per map file, so
`live_board.md` adds cases). A failure names the row and the missing test: fix the name to match `grep -n 'def test_'`
of that file, never by removing the row.

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both pass (no Python changed).

- [ ] **Step 7: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' --grep='^docs: add spec and plan for F1:' | head -n1)
git add docs/project/engine-test-map/live_board.md docs/project/engine-test-map/README.md
git commit -F - <<EOF
docs(test-map): map the tests of the live board as added rows

Plan-Hash: $HASH
EOF
```

---

### Task 2: `docs/project/engine-deviations.md`: the adoption at a re-read, and three new deviations

**Files:**
- Modify: `docs/project/engine-deviations.md:2091-2110` (section "A board run adopts a milestone whose own run is
  live", the last section of the file)
- Modify: `docs/project/engine-deviations.md` (append three sections at the end of the file)

**Interfaces:**
- Consumes: the shas of `git log --oneline dev..HEAD`; the test names of the spec §4.
- Produces: three new headings, whose GitHub anchors no other task links to:
  `## A board run re-reads the board at each pick`, `## A plan or checkpoint of another card text is not reused`,
  `## A card that shows its note may end with no commit`.

- [ ] **Step 1: Check that the sections do not exist yet and every sha is on this branch**

Run:

```bash
grep -c 'A board run re-reads the board at each pick\|A plan or checkpoint of another card text\|A card that shows its note' docs/project/engine-deviations.md
for h in fc1658ea 258344b3 cd38da85 aca4b9ea e8f410cb 5e8d29d8 e4afd5f1 3daeb995 91cae00c 0c01cb6a b5c6543f 72db6319 f229cd8c 0034d6fd 92c5fdab 27e36c6b cd3ec6f9 98e1ce8c 3adbd67f 91a761e5 c7f205b5 c1151be7 52407992 16106c11 06a31b82 c5f403cd b63c1929 dbc8c0b2 1c711e68 62bc2819 c7658440 020c39c6 c16f767f; do git log --oneline dev..HEAD | grep -q "^$h" || echo "MISSING $h"; done
```

Expected: `0`, and no `MISSING` line.

- [ ] **Step 2: D1, edit the `unlit` bullet of "A board run adopts a milestone whose own run is live"**

Replace these two lines (l.2091-2092):

```markdown
  `UNREADABLE_POLLS` reads in a row that raise end the wait `escalated`. A card run, a story run, another milestone's
  run, or the adopted run holding a key of another open milestone still refuses the whole board.
```

with:

```markdown
  `UNREADABLE_POLLS` reads in a row that raise end the wait `escalated`. A card run, a story run, another milestone's
  run, or the adopted run holding a key of another open milestone still refuses the whole board, at launch
  (`preflight`) only. At a re-read (`BoardPreflightService.reread`, `_judged_claims`) such a foreign claim sets only
  that milestone aside, its reason `"ClaimedError: <message>"`, and the milestone is judged again at each pick; a
  started milestone is left out of the claim check. A `ClaimedError` at dispatch (`BoardMilestoneService.dispatch`)
  whose holder is the milestone's own milestone run is an adoption of that run, not an escalation.
```

- [ ] **Step 3: D1, add the pins**

Replace these lines (the end of the section's **Differs from.** bullet, l.2104-2105):

```markdown
  `::test_the_program_s_own_reader_judges_a_run_by_its_id` and
  `::test_the_program_s_own_reader_lets_a_dependent_run_once_the_adopted_run_ended_done` (same file).
```

with:

```markdown
  `::test_the_program_s_own_reader_judges_a_run_by_its_id` and
  `::test_the_program_s_own_reader_lets_a_dependent_run_once_the_adopted_run_ended_done` (same file). At a re-read
  and at dispatch they are
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
  `::test_a_reread_adopts_a_milestone_whose_own_run_went_live` and
  `::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join` (same file), and
  `tests/modules/runs/application/services/test_live_board_service.py::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`
  and `::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside` (same file).
```

- [ ] **Step 4: D1, add the commits**

Replace the last two lines of the section's **Commit.** bullet (l.2109-2110):

```markdown
  program's own reader over real run rows`; 2580ecc0, `fix(runs): a board run waits for the adopted run by its id, not
  the milestone's newest run`.
```

with:

```markdown
  program's own reader over real run rows`; 2580ecc0, `fix(runs): a board run waits for the adopted run by its id, not
  the milestone's newest run`; fc1658ea, `feat(runs): a claim by the milestone's own run at dispatch is an adoption`;
  258344b3, `feat(runs): LiveBoardService waits for a milestone the re-read adopts`.
```

- [ ] **Step 5: D2, D3, D4, append three sections at the end of the file**

Append, after the last line of the file (one blank line before the first new heading):

```markdown
## A board run re-reads the board at each pick

- **`am`.** `run_board` reads the board once, at launch: a milestone added, canceled or re-linked while the board
  runs is not seen until the next `run_board`.
- **`unlit`.** `LiveBoardService` re-reads the board through `BoardPreflightService.reread` at each pick: at launch,
  when a milestone run or an adopted wait ends, and every `BLOCKER_POLL_SECONDS` while a milestone runs. A new open
  milestone that passes every launch check joins; one canceled, archived or closed before it started drops out with
  its edges; a `blocked_by` change of a milestone not started takes effect at the next pick; a dependent not started
  of a blocker marked `merged` moves to the base branch. A started milestone keeps the prefix and base it started with
  and is never interrupted. A milestone that fails one check of its own is set aside alone and judged again at each
  pick; only an unreadable board or a cycle freezes the whole board, keeping the last good plan. `board_plan_diff`
  gives the report's `changes` (`joined`, `dropped`, `edges`, `base`), the loop adds `set_aside` and `frozen`, each
  distinct reason once, and `board_change_comment` words one `unlit` comment on the milestone card for each `joined`,
  `base` and `set_aside` change. With nothing running and nothing to start the loop ends; each milestone not started
  is `blocked`, with `blocked_by` or `reason`.
- **Differs from.** No recording: no board scenario changes the board while it runs. The `unlit` pins are
  `tests/modules/runs/application/logic/test_board_plan_diff.py::test_board_plan_diff`;
  `tests/modules/runs/application/services/test_board_preflight_service.py::test_a_reread_holds_a_milestone_added_since`,
  `::test_a_reread_drops_a_milestone_canceled_since`,
  `::test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged`,
  `::test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit`,
  `::test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`,
  `::test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`,
  `::test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`,
  `::test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`,
  `::test_a_reread_adopts_a_milestone_whose_own_run_went_live`,
  `::test_a_reread_keeps_the_adopted_run_of_a_started_milestone`, `::test_a_reread_writes_nothing`,
  `::test_a_misshapen_new_milestone_is_set_aside_and_the_others_join`,
  `::test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone`,
  `::test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside`,
  `::test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone`,
  `::test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`,
  `::test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`, `::test_a_cycle_between_milestones_still_raises`,
  `::test_an_unreadable_board_still_raises`,
  `::test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`,
  `::test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it` (same file);
  `tests/modules/runs/application/services/test_live_board_service.py::test_a_milestone_added_while_another_runs_joins_and_runs`,
  `::test_a_not_started_milestone_canceled_meanwhile_is_never_run`,
  `::test_a_started_milestone_canceled_on_the_board_keeps_its_entry`,
  `::test_a_blocker_set_aside_by_the_reread_holds_its_dependent`,
  `::test_a_running_blocker_closed_on_the_board_holds_its_dependent_until_its_run_ends_done`,
  `::test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked`,
  `::test_the_reread_runs_off_the_loop_while_a_milestone_runs`, `::test_a_started_milestone_is_dispatched_once`,
  `::test_two_runs_ending_in_one_wake_are_both_recorded_before_the_next_pick`,
  `::test_a_pause_left_pending_when_a_run_ends_is_cancelled_before_the_next_pick`,
  `::test_a_base_exception_ends_the_loop_and_propagates`,
  `::test_a_new_milestone_blocked_by_a_running_one_starts_after_it`,
  `::test_an_edge_removed_meanwhile_lets_the_milestone_start`,
  `::test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch`,
  `::test_every_milestone_shares_one_semaphore`,
  `::test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch`,
  `::test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs`,
  `::test_an_edge_added_meanwhile_holds_the_dependent_back`,
  `::test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`,
  `::test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked`,
  `::test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`,
  `::test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs`,
  `::test_a_set_aside_is_recorded_once_and_commented_on_its_card`,
  `::test_a_milestone_repaired_meanwhile_joins_at_the_next_pick`,
  `::test_a_foreign_claim_at_a_reread_sets_one_milestone_aside`,
  `::test_a_comment_the_board_refuses_is_dropped_and_the_change_kept`,
  `::test_a_pick_writes_its_comments_before_it_starts_a_milestone`,
  `::test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry`,
  `::test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once`,
  `::test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason`,
  `::test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started`,
  `::test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run`,
  `::test_a_milestone_adopted_at_launch_is_waited_for_not_started` (same file);
  `tests/modules/runs/application/logic/test_board_change_comment.py::test_board_change_comment`;
  `tests/modules/runs/application/services/test_board_run_service.py::test_the_live_payload_lists_the_changes_and_the_joined_milestone_last`,
  `::test_engine_without_a_prefix_reader_is_the_fixed_engine`,
  `::test_run_takes_a_milestone_added_while_the_board_runs` (same file);
  `tests/modules/runs/application/services/test_detach_board_service.py::test_a_detached_board_run_is_live`.
- **Commit.** `cd38da85` `feat(runs): board_plan_diff lists the board-level changes between two board plans`;
  `aca4b9ea` `feat(runs): reread runs the board preflight again, started milestones kept`; `e8f410cb` `feat(runs):
  reread sets an unsound milestone aside alone`; `5e8d29d8` `refactor(runs): move the milestone waits out of
  BoardRunService`; `e4afd5f1` `feat(runs): LiveBoardService re-reads the board at every pick`; `3daeb995`
  `feat(runs): LiveBoardService cancels its running milestones on a BaseException`; `91cae00c` `test(runs):
  LiveBoardService takes edges, base and prefix at each pick and shares one semaphore`; `0c01cb6a` `feat(runs):
  LiveBoardService holds a dependent on a blocker that left the board unlanded`; `b5c6543f` `feat(runs):
  board_change_comment words the card comment of a board change`; `fc1658ea` `feat(runs): a claim by the milestone's
  own run at dispatch is an adoption`; `72db6319` `feat(runs): LiveBoardService records, comments and reports a
  milestone the re-read sets aside`; `f229cd8c` `feat(runs): LiveBoardService freezes on a re-read that raises and
  records it once`; `258344b3` `feat(runs): LiveBoardService waits for a milestone the re-read adopts`; `0034d6fd`
  `feat(runs): BoardRunService.engine runs the live loop when given a prefix reader`; `92c5fdab` `feat(runs): run and
  the detached board run use the live loop`.

## A plan or checkpoint of another card text is not reused

- **`am`.** A plan that holds the validated marker is reused, and a saved checkpoint is continued, whatever the card's
  title and description say now.
- **`unlit`.** `mark_validated` signs a plan with the line `<!-- task-pipeline: card-text <8 hex> -->`, the first 8 hex
  digits of the SHA-256 of the card's title, a NUL and its description (`card_text_digest`). On a fresh walk
  `PlanCheckService.find_validated_plan` keeps a plan of the card only when it holds the validated marker and its
  card-text line matches the card now or it has none; every other plan of the card, an unreadable one included, is
  deleted, and so is every spec of the card that no kept plan shares a name with. `DocsCommitService.commit_documents`
  stages those deletions in the one documents commit. A checkpoint saved for another title or description is not
  continued: the walk starts fresh and the lane records a `warning` notice `stale_checkpoint_dropped` naming the
  checkpoint's `seq`, the card and the differing fields.
- **Differs from.** No recording: no scenario rewords a card between two attempts. The `unlit` pins are
  `tests/modules/workflow/application/logic/test_plan_check.py::test_card_text_digest`,
  `::test_a_mapping_and_an_object_give_the_same_digest`, `::test_card_text_of`, `::test_is_current`,
  `::test_the_suffix_with_a_digest_adds_the_card_text_line_once`, `::test_the_suffix_with_a_digest_is_applied_once`,
  `::test_a_digest_that_is_not_eight_lowercase_hex_is_refused` (same file);
  `tests/modules/workflow/application/services/test_plan_check_service.py::test_mark_validated_writes_the_card_text_line_once`,
  `::test_a_plan_signed_for_another_text_is_discarded_with_its_spec`, `::test_a_draft_never_validated_is_discarded`,
  `::test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit`,
  `::test_a_plan_signed_before_the_digest_is_kept`, `::test_only_this_cards_documents_are_removed`,
  `::test_without_a_worktree_nothing_is_removed`,
  `::test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found`,
  `::test_an_unreadable_plan_is_discarded`, `::test_a_worktree_with_no_documents_folders_answers_not_found`,
  `::test_a_folder_named_like_a_plan_is_left_alone`, `::test_a_bad_card_id_raises_before_anything_is_removed`,
  `::test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds` (same file);
  `tests/modules/workflow/adapters/test_disk_files.py::test_remove_deletes_a_file`,
  `::test_remove_of_a_missing_file_raises` (same file);
  `tests/modules/workflow/application/services/test_docs_commit_service.py::test_discarded_tracked_documents_are_deleted_in_the_documents_commit`,
  `::test_a_discarded_path_the_reset_removed_is_skipped`, `::test_without_discarded_paths_the_commit_is_as_before`,
  `::test_ignored_documents_leave_the_discarded_paths_alone`,
  `::test_an_index_check_that_fails_propagates_before_any_add` (same file);
  `tests/modules/workflow/application/services/test_stale_documents.py::test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review`,
  `::test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit` (same file);
  `tests/modules/workflow/application/services/test_task_declared.py::test_the_task_digest_did_not_change`,
  `::test_docs_commit_takes_discarded_from_the_plan_check_result` (same file);
  `tests/modules/runs/application/logic/test_checkpoint_card_text.py::test_checkpoint_card_text`,
  `::test_stale_fields` (same file);
  `tests/modules/runs/application/services/test_lane_service.py::test_a_checkpoint_saved_for_another_description_is_not_continued`,
  `::test_a_resume_starts_a_reworded_card_afresh_and_records_why`,
  `::test_a_checkpoint_of_the_same_text_is_continued_as_before`,
  `::test_a_checkpoint_that_holds_no_card_is_continued_as_before` (same file).
- **Commit.** `27e36c6b` `feat(workflow): plan_check.card_text_digest digests a card's title and description`;
  `cd3ec6f9` `feat(workflow): plan_check reads a plan's card-text line and tells a current plan`; `98e1ce8c`
  `feat(workflow): plan_check.marker_suffix signs a plan for a card-text digest once`; `3adbd67f` `feat(workflow):
  Files.remove deletes a file and raises for a missing one`; `91a761e5` `feat(workflow): mark_validated signs a plan
  for the card's title and description`; `c7f205b5` `feat(workflow): plan_check discards the card's stale plans and
  specs on a fresh walk`; `c1151be7` `feat(workflow): discarded_paths reads the paths a plan_check answer discarded`;
  `52407992` `feat(workflow): docs_commit stages the deletions plan_check left in its one documents commit`;
  `16106c11` `test(workflow): on the real git a stale walk leaves a clean tree at review`; `06a31b82` `feat(runs):
  checkpoint_card_text and stale_fields read the card a checkpoint was saved for`; `c5f403cd` `feat(runs): the lane
  drops a checkpoint saved for another card text and records why`.

## A card that shows its note may end with no commit

- **`am`.** A clean branch with zero commits always blocks at `implement` ("implementation produced nothing to
  ship").
- **`unlit`.** A card whose description has exactly one line `Output: note <path>` (`note_path`; a path that starts
  with `/` or has a `..` segment is no declaration) declares a note. Both review gates block a dirty tree first,
  whatever the card declares. With zero commits, a note that exists in the worktree and is not empty gives the warning
  `note card: no commit, note at <path>`; a missing or empty note blocks at `implement`. A card with commits is judged
  by its trailers as any card. The walk's results hold `"note": {"path": "<worktree>/<path>"}`, and the done comment
  names it on the line `note: <absolute path>`. The note stays in the card's worktree.
- **Differs from.** No recording: every recorded card ends with commits. The `unlit` pins are
  `tests/modules/workflow/application/logic/test_note_card.py::test_note_path`;
  `tests/modules/workflow/application/logic/test_gates.py::test_the_note_rule_in_both_review_gates`;
  `tests/modules/workflow/application/services/test_agent_runner.py::test_the_review_gates_get_the_note_read_in_the_worktree`,
  `::test_an_unreadable_note_reads_as_missing_and_nothing_raises`,
  `::test_adopting_a_recorded_review_reads_the_note_again` (same file);
  `tests/modules/workflow/application/services/test_walk_service.py::test_the_summary_names_the_declared_note`;
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_names_the_note_after_the_commits`;
  `tests/modules/runs/application/services/test_card_run_service.py::test_a_card_run_judges_the_declared_note`,
  `::test_the_done_comment_of_a_note_card_names_the_note`,
  `::test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done` (same file).
- **Commit.** `b63c1929` `feat(workflow): note_path reads the one Output: note line of a card`; `dbc8c0b2`
  `feat(workflow): the review gates pass a present note in place of commits`; `1c711e68` `feat(runs): the done comment
  names the note of a note card`; `62bc2819` `feat(workflow): the review gates get the declared note, read in the
  worktree`; `c7658440` `feat(workflow): the walk's results name the note a card declares`; `020c39c6` `test(runs): a
  note card's run reads its note, warns, and names it in the done comment`; `c16f767f` `test(workflow): an unreadable
  note is a real refused file, not a mocked port`.
```

- [ ] **Step 6: Check the result**

Run:

```bash
grep -c '^- \*\*Milestone 5\.\*\*' docs/project/engine-deviations.md
tail -n 60 docs/project/engine-deviations.md | grep -c '^- \*\*Milestone 5'
grep -n 'at launch\|(`preflight`) only' docs/project/engine-deviations.md | tail -n 3
```

Expected: the first count is the same as before this task (the new sections add none), the second is `0`, and the
third shows the D1 sentence.

- [ ] **Step 7: Run the gates**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' --grep='^docs: add spec and plan for F1:' | head -n1)
git add docs/project/engine-deviations.md
git commit -F - <<EOF
docs(deviations): the live board, a stale plan or checkpoint, and the note card

Plan-Hash: $HASH
EOF
```

---

### Task 3: `docs/project/board-contract.md`: the note line and the `unlit` comments

**Files:**
- Modify: `docs/project/board-contract.md` (append sections 8 and 9 after section 7, the end of the file)

**Interfaces:**
- Consumes: `unlit/modules/workflow/application/logic/note_card.py` (`note_path`),
  `unlit/modules/runs/application/logic/board_change_comment.py` (`JOINED`, `AROUND`, `board_change_comment`),
  `unlit/modules/runs/application/logic/comments.py` (`CAP = 1500`, `ELLIPSIS = "…"`),
  `unlit/modules/runs/application/services/live_board_service.py` (`LiveBoardService.run` docstring, the comment rule).
- Produces: the anchors `#8-the-note-line` and `#9-the-unlit-comments-on-a-milestone-card`, which Task 4 links to as
  `docs/project/board-contract.md#8-the-note-line` and
  `docs/project/board-contract.md#9-the-unlit-comments-on-a-milestone-card`. They link back to the README anchors
  `#card-text-a-run-reads` and `#a-board-run-follows-the-board`, which Task 4 creates.

- [ ] **Step 1: Confirm the sections do not exist yet**

Run: `grep -n '^## ' docs/project/board-contract.md`
Expected: the last heading is `## 7. The `Plan-Key` trailer`; no `## 8.` or `## 9.`.

- [ ] **Step 2: Confirm the texts against the code**

Run:

```bash
grep -n 'JOINED =\|"base":\|"set_aside":' unlit/modules/runs/application/logic/board_change_comment.py
grep -n '^CAP\|^ELLIPSIS' unlit/modules/runs/application/logic/comments.py
grep -n '_DECLARATION =\|startswith("/")' unlit/modules/workflow/application/logic/note_card.py
```

Expected:

```
5:JOINED = "unlit: this milestone joined the running board run."
9:    "base": ("unlit: the board run moved this milestone's base: ", "."),
10:    "set_aside": ("unlit: the board run set this milestone aside: ", "\nIt is judged again at every pick."),
8:CAP = 1500
12:ELLIPSIS = "…"
6:_DECLARATION = re.compile(r"Output: note +(\S+)")
36:    if path.startswith("/") or ".." in path.split("/"):
```

If any text differs, write the section below with the code's text, not the plan's.

- [ ] **Step 3: Append sections 8 and 9**

Append, after the last line of the file (one blank line before the first new heading):

```markdown
## 8. The note line

A card's `description` is free text to the board. The line `Output: note <path>` in it is a convention of the run
engine, not a board field: the board stores it as part of the text, and this contract has no note field
([README, Card text a run reads](../../README.md#card-text-a-run-reads)).
The engine reads it with `note_path`: a description line (`str.splitlines`) that, stripped, is in full the
case-sensitive `Output: note`, one or more spaces, and a path of one or more characters that are not whitespace.
Exactly one such line names the note; none, or several, name no note. A path that starts with `/`, or has a
`/`-separated segment that is exactly `..`, names no note either: the card is then an ordinary card. The path is
relative to the card's worktree.

## 9. The `unlit` comments on a milestone card

A board run (`unlit run --board`) writes one comment on a milestone's card for each `joined`, `base` and `set_aside`
change it records ([README, A board run follows the board](../../README.md#a-board-run-follows-the-board)), in the
order it records them and before it starts any milestone of that pick. It adds each one through `comment_add`, author
`unlit`. A comment is never retried: a `BoardError` from `comment_add` is dropped and the change stays recorded,
because `comment_add` is not safe to repeat (section 3). The bodies, verbatim from `board_change_comment`:

| change | body |
|---|---|
| `joined` | `unlit: this milestone joined the running board run.` |
| `base` | `unlit: the board run moved this milestone's base: <old> -> <new>.` |
| `set_aside` | `unlit: the board run set this milestone aside: <reason>`, a new line, then `It is judged again at every pick.` |

A body is at most `comments.CAP` (1500) characters. When it would be longer, only the detail (`<old> -> <new>` or
`<reason>`) is cut: its head is kept and followed by `comments.ELLIPSIS` (`…`), so that the body is exactly `CAP`
characters. No other change (`dropped`, `edges`, `frozen`) gets a comment.
```

- [ ] **Step 4: Check the result**

Run:

```bash
grep -n '^## 8\. The note line\|^## 9\. The `unlit` comments on a milestone card' docs/project/board-contract.md
grep -c 'names no note either' docs/project/board-contract.md
```

Expected: both headings found, and `1`.

- [ ] **Step 5: Run the gates**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' --grep='^docs: add spec and plan for F1:' | head -n1)
git add docs/project/board-contract.md
git commit -F - <<EOF
docs(board-contract): the note line and the unlit comments on a milestone card

Plan-Hash: $HASH
EOF
```

---

### Task 4: `README.md`: the live board, card text a run reads, and the note card

**Files:**
- Modify: `README.md:699` (the bullet "A board run adopts a milestone that is already running", section `## Runs`)
- Modify: `README.md:725` (insert two subsections directly before `### The shape a run accepts`)

**Interfaces:**
- Consumes: the anchors of Task 3, `docs/project/board-contract.md#8-the-note-line` and
  `docs/project/board-contract.md#9-the-unlit-comments-on-a-milestone-card`.
- Produces: the README anchors `#a-board-run-follows-the-board` and `#card-text-a-run-reads` that Task 3's sections
  link to.

- [ ] **Step 1: Confirm the subsections do not exist yet**

Run: `grep -n '^### A board run follows the board\|^### Card text a run reads\|^### The shape a run accepts' README.md`
Expected: only `725:### The shape a run accepts`.

- [ ] **Step 2: R1, edit the adoption bullet**

Replace this line (l.699):

```markdown
  for it as for any milestone. Any other live run that holds a claim of the board still refuses the whole board.
```

with:

```markdown
  for it as for any milestone. At launch, any other live run that holds a claim of the board still refuses the whole
  board. After launch, at a re-read, such a claim sets only its own milestone aside, and that milestone is judged
  again at every pick ([A board run follows the board](#a-board-run-follows-the-board)).
```

- [ ] **Step 3: R2 and R3, insert two subsections**

Insert directly before the line `### The shape a run accepts` (with one blank line after the inserted text, so the
heading keeps its blank line above it):

```markdown
### A board run follows the board

`unlit run --board` reads the board again at each **pick**, and each pick decides what starts next.

- **When it re-reads.** At launch; right after a milestone run or an adopted wait ends; and every minute
  (`BLOCKER_POLL_SECONDS`, 60) while a milestone runs. A re-read writes nothing to the board.
- **What it takes.** A new open milestone that passes every launch check joins, and starts once its blockers are met.
  A milestone that is canceled, archived or no longer open, and was not started, drops out with its edges. A
  `blocked_by` change on a milestone not started takes effect at the next pick. When a blocker is marked `merged`, a
  dependent not started moves to the base branch. A started milestone is never changed or interrupted: it keeps the
  prefix and the base it started with, and runs to its end whatever the board says.
- **One bad milestone is set aside alone.** A milestone that fails one check of its own is set aside: a misshapen
  milestone, a story held back by an open card outside the milestone, a blank or clashing prefix (its own or a
  blocker's), two blockers to stack on, or a claim held by another live run. The other milestones go on, and a
  milestone that waits on it keeps waiting. It is judged again at every pick, so a milestone you repair joins at the
  next pick. The reason is recorded once for each distinct text.
- **Only two faults freeze the board.** An unreadable board, or a cycle between milestones, freezes the whole board:
  the last good plan stays, running milestones go on, and nothing new starts. The reason is recorded once for each
  distinct text. The next pick that reads the board ends the freeze.
- **Adoption at a pick.** A milestone whose own run went live in another process is adopted and waited for, not
  started. When a milestone is dispatched and its own milestone run holds the claim, that is an adoption too, not an
  escalation.
- **The end.** When nothing runs, the loop re-reads once more; when nothing can start, it ends. Each milestone not
  started is `blocked`, with `blocked_by` (its unmet blockers), or with `reason` when it is set aside or the board is
  frozen.
- **Records.** The report gets `changes`: a list of `{"change", "milestone_id", "detail"}`. `change` is one of
  `joined`, `dropped`, `edges`, `base`, `set_aside` and `frozen`; `milestone_id` is `""` for `frozen`. A `joined`,
  `base` or `set_aside` change also adds one comment by `unlit` on the milestone card, so `unlit show <milestone>`
  shows it ([board contract, section 9](docs/project/board-contract.md#9-the-unlit-comments-on-a-milestone-card)).
  In the report's `milestones`, the milestones that joined come after the launch ones.

### Card text a run reads

A run reads a card's title and description as they are now, not as they were when an earlier attempt saved its work.

- **A plan of another card text is not reused.** After `validate_plan`, the step `mark_validated` signs the plan with
  the marker `<!-- task-pipeline: validated -->` and the line `<!-- task-pipeline: card-text <8 hex> -->`: the first
  8 hex digits of the SHA-256 of the card's title, a NUL and its description. On a fresh walk, `plan_check` keeps a
  plan of the card in `docs/superpowers/plans` of its worktree only when it holds the marker and its card-text line
  matches the card now, or it has no card-text line (a plan signed before the digest). Every other plan of the card is
  deleted: one signed for another text, a draft never validated, and one that cannot be read. So is every spec of the
  card in `docs/superpowers/specs` that no kept plan shares a name with. The deletions go into the one documents
  commit (`docs_commit`).
- **A checkpoint of another card text is dropped.** When a subtask would continue from a checkpoint saved for another
  title or description of its card, the run drops the checkpoint and the walk starts fresh. The run records a warning
  `stale_checkpoint_dropped` that names the checkpoint, the card and the fields that differ (`title`,
  `description`).
- **A note card may end with no commit.** A card declares a note with one line of its description,
  `Output: note <path>`, the path relative to the card's worktree
  ([board contract, section 8](docs/project/board-contract.md#8-the-note-line)). A path that starts with `/` or has a
  `..` segment is no declaration at all, and neither are two such lines: the card is then an ordinary card. A dirty
  tree blocks first, whatever the card declares. With no commit, a card that declares a note ends `done` when the note
  exists and is not empty: the run warns `note card: no commit, note at <path>`. A missing or empty note blocks at
  `implement`. A card with commits is judged as any card. The done comment of a card that declares a note names it
  on the line `note: <absolute path>`, the worktree joined with the declared path. The note stays in the card's
  worktree: the run does not commit or copy it.
```

- [ ] **Step 4: Check the result against the Review Focus**

Run:

```bash
grep -n '^### A board run follows the board\|^### Card text a run reads\|^### The shape a run accepts' README.md
grep -c 'At launch, any other live run' README.md
grep -c 'a story held back by an open card outside the milestone' README.md
grep -c 'is no declaration at all' README.md
grep -c 'note: <absolute path>' README.md
grep -c 'A dirty$\|A dirty tree blocks first\|tree blocks first, whatever the card declares' README.md
grep -c 'a draft never validated' README.md
grep -n 'ValueError\|MilestoneBlockersError\|CardShapeError\|CensusOrderError\|StoryBlockedError\|_judged_claims' unlit/modules/runs/application/services/board_preflight_service.py | sed -n '1,40p'
```

Expected: the three headings in that order (the two new ones before `### The shape a run accepts`); each count at
least `1`. In the last output, the refusals `reread` catches into `reasons` (a prefix `Exception` or `ValueError`,
`ValueError` of `bases_lookups`, `MilestoneBlockersError`, `CardShapeError`, `CensusOrderError`, `StoryBlockedError`,
and the claims of `_judged_claims`) each match one item of the set-aside bullet: misshapen milestone (`CardShapeError`,
`CensusOrderError`), a story held back (`StoryBlockedError`), a prefix (`ValueError` or the prefix reader's
`Exception`, its own or a blocker's), two blockers (`MilestoneBlockersError`), a claim (`_judged_claims`). If one has
no item, add it to the bullet.

- [ ] **Step 5: Run the gates**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 6: Confirm only the five files changed**

Run: `git diff --name-only HEAD~3`
Expected: exactly these five paths, in any order: `README.md`, `docs/project/board-contract.md`,
`docs/project/engine-deviations.md`, `docs/project/engine-test-map/README.md`,
`docs/project/engine-test-map/live_board.md`. (`HEAD~3` is the commit before Task 1; the README change is not yet
committed, and `git diff` against a commit includes the working tree.)

- [ ] **Step 7: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' --grep='^docs: add spec and plan for F1:' | head -n1)
git add README.md
git commit -F - <<EOF
docs(readme): the live board, card text a run reads, and the note card

Plan-Hash: $HASH
EOF
```
