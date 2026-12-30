# Five small faults: plan

**Goal:** five faults found while the live board landed are closed, each by a refusal with a clear text or by one
more pass of code that exists.

**Spec:** `docs/superpowers/specs/2026-12-30-small-faults-design.md` (requirements F1.1 to F5.4). Read the section
of the fault before any of its cards. Where this plan and the spec differ, the spec is right: stop and say so.

**Shape:** five stories, one per fault, 11 cards of code and tests and 4 cards of documentation. No story needs
another: any of them can be left out, in any combination.

**When:** after the slot line (milestone `ca745332`) has landed on `dev`. Cut every card from that `dev`.

## Rules for every card

- Gates, all green after every card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines, code and tests together. Every estimate below already holds the factor 1.6 for
  its whole-run tests and its tests with real processes. A card at 160 or above names its split; a card that passes
  300 stops and splits there.
- Before creating a file run `uv run xarch where <path>`. Fix what `xarch check` reports by its `fix:` line. When a
  guard still refuses, or its fix asks for a change outside the card, **stop and escalate**. Never loosen the
  profile, a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Tests run real code; only the edges are faked. Where a card says `monkeypatch`, it replaces one method of a real
  object for one test, as the existing tests of that file do. Files only under `tmp_path` or the sandbox of
  `tests/fakes/edges.py`; never the real data folder. No test sleeps or reads the wall clock; a thread or a child
  process is held and let go through events and pipes.
- A use case's test is one Given / When / Then table, every row a `pytest.param` with an `id`.
- **No existing test is edited**, except where a card names the file and says "add", and for the one case card 3.2
  names. An existing test that fails is a finding: stop and report it, do not adapt the test.
- **Not changed by any card:** the shape of anything in `runs.db` or the board's database; every command, option,
  event kind and exit code; `tests/recordings/`; the files the slot line's plan changes, the README aside.

## Order of the faults

By how likely the fault is, times the harm when it happens.

| # | Fault | Likely | Harm | Why here |
|---|---|---|---|---|
| 1st | 5: a suite's memory counted too low | Measured: 31% of the claims since 12-28, on every full day. | The governor starts a suite with about 1 GB less room than it needs, exactly when memory is short. | The only fault that happens daily, and its fix is the smallest. |
| 2nd | 3: a mark unwritten after a lock | Needs another process to hold the board's database for 10 s at the instant a card ends: rare, and the board is the busiest file on the machine. | Silent and lasting: a `done` run leaves a card `in_progress`, nothing repairs it, and the next run of the milestone reads the card as open. | Wrong state with no way back and no word. |
| 3rd | 1: a card built again on foreign work | Needs a person to set a built card back and to change what stands before it, in one edit. Rare, but the README invites it. | The run ends `escalated`, every resume repeats it, and the text says "do NOT re-run". No work is lost. | Loud and blocking, with a way out by hand. |
| 4th | 2: comments lost after a kill | Needs a kill in the instant a card ends (2b), or during a post under a canceled story (2a). | A comment is missing. The work and the board's statuses are right. | Rare, and the harm is information only. |
| 5th | 4: the SQL client | Item 1 needs side files replaced under live threads, and the one known cause of that is fixed. Items 3 and 5: no path reaches them (spec 6.1). | The highest of all when reached: a crashed run process, or a committed write that is not in the database. | Very unlikely times very bad. Card 4.1 is the one to keep if only one is built. |

## Cards

| Card | Title | Estimate | Blocked by |
|---|---|---|---|
| 5.1 | resources: a class's cost rises at once and falls slowly | 100 | none |
| 5.2 | docs: the README on the cost of a class | docs | 5.1 |
| 3.1 | runs: the marks a finished run may write | 110 | none |
| 3.2 | runs: a run that ends clean catches the board up | 165 | 3.1 |
| 3.3 | docs: the README on a mark the board missed | docs | 3.2 |
| 1.1 | runs: the branches a branch of the plan stands on | 95 | none |
| 1.2 | runs: a card to build again must stand on what its branch was cut from | 135 | 1.1 |
| 1.3 | tests: whole runs with a card built again | 145 | 1.2 |
| 1.4 | docs: the README on a built card set back | docs | 1.3 |
| 2.1 | runs: a resume posts the comments of its run's own cards | 105 | none |
| 2.2 | runs: a card recorded done with no done comment gets a short one | 160 | 2.1 |
| 2.3 | docs: the README on comments after a kill | docs | 2.2 |
| 4.1 | infra: a thread closes only its own connection, and a lost write is loud | 175 | none |
| 4.2 | infra: no fork while another thread holds a connection | 115 | 4.1 |
| 4.3 | infra: side files replaced while a connection opens | 110 | 4.1 |

Code and tests: about 1,415 lines. A card is blocked only by cards of its own story.

Files that two stories edit, in different places: `unlit/modules/runs/application/services/milestone_engine_service.py`
(3.2 at the end of `run`, 2.1 and 2.2 at its start) and `README.md` (5.2, 3.3, 1.4, 2.3, each its own rows). Built
in one milestone, chain the stories in the order above so no lane merges these files; nothing in one needs the
other.

---

## Story 5: the cost of a class

### Card 5.1: resources: a class's cost rises at once and falls slowly

Goal: F5.1 to F5.4 (spec 7.2).

Files:
- `unlit/modules/resources/domain/limits.py`
- `unlit/modules/resources/application/ports/step_costs.py`
- `unlit/modules/resources/adapters/runstore_step_costs.py`
- `unlit/modules/resources/application/services/machine_service.py`
- `tests/modules/resources/adapters/test_runstore_step_costs.py` (add)
- `tests/modules/resources/application/test_show_resources.py` (add)

Contract:
- `COST_LONG_WINDOW = 300`, with the docstring "How many of the newest measured steps of a class its cost may not
  fall below the 90th percentile of."
- `StepCosts.settled(self, kind: SlotKind) -> tuple[StepUse, ...]`: the newest `COST_LONG_WINDOW` measured steps of
  the class, newest first; `()` when none is recorded or the store refuses.
- `RunstoreStepCosts.settled`: as `recent`, asking `ShowStepCosts(kind, COST_LONG_WINDOW)`.
- `MachineService.costs()`: for each class, the larger of `class_cost(recent(kind), default)` and
  `class_cost(settled(kind), default)`, read at every call.

Tests, in `test_runstore_step_costs.py`:
- `test_the_settled_costs_are_the_newest_three_hundred_the_store_shows`: the adapter asks
  `ShowStepCosts("gate", 300)` and answers the rows as `StepUse` values.
- `test_a_refusing_store_gives_no_settled_costs`.

Tests, in `test_show_resources.py`, each writing rows with `write_step_costs` and reading `costs` of the view:
- `test_a_cost_that_fell_in_the_newest_fifty_is_held_by_the_long_window`: 250 suites that need 5,000 MiB, then 50
  that need 4,000: the gate cost is 5,000 (F5.2; today's rule gives 4,000).
- `test_ten_heavy_steps_among_the_newest_fifty_count_at_once`: 290 suites of 2,000 MiB, then 10 of 5,000: the cost
  is 5,000 (it rises as fast as today).
- `test_fewer_steps_than_the_long_window_are_judged_on_all_of_them`: 60 suites; the cost is the larger of the two
  percentiles over 50 and over 60.
- `test_the_long_window_falls_once_fewer_than_a_tenth_are_heavy`: 29 suites of 5,000 MiB followed by 271 of 4,000:
  the cost is 4,000.
- `test_the_agent_cost_takes_the_larger_too`.
- `test_fewer_than_the_minimum_give_the_default_in_both_windows`.

Must not change: `class_cost`, `need_mb` and `tests/modules/resources/application/logic/test_step_cost.py`;
`StepCosts.recent` and the two existing tests of the adapter; `ShowStepCosts` and the reader's query.

Stop if: an existing test of `ClaimSlot`, `ReleaseSlot` or `ShowResources` changes its answer.

Estimate: 25 lines of code, 75 of tests.

### Card 5.2: docs: the README on the cost of a class

The sentence of spec 7.6, in "Resources", paragraph **Costs**. Nothing else in that section: the slot line's card 13
owns the rest.

---

## Story 3: a mark unwritten after a lock

### Card 3.1: runs: the marks a finished run may write

Goal: a way to write `done` over `in_progress` only (F3.1, F3.2). No run calls it yet.

Files:
- `unlit/modules/runs/application/logic/missing_marks.py`
- `unlit/modules/runs/application/services/mark_repair_service.py`
- `tests/modules/runs/application/logic/test_missing_marks.py` (add)
- `tests/modules/runs/application/services/test_mark_repair_service.py` (add)

Contract:
- `unfinished_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]`: one `Mark(card,
  "done", was)` per row run `done` whose board status is `in_progress`, in the order of `rows`; none for any other
  row or board status, or for a card `board` lacks. Statuses compare in lower case; `was` is as given.
- `MarkRepairService.finish(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) ->
  list[str]`: what `repair` does and answers, with the marks of `unfinished_marks` in place of `missing_marks`: the
  same warnings, the same notices `mark_repaired` and `mark_not_repaired`, the same errors, safe to repeat.

Tests, logic:
- `test_a_done_row_the_board_shows_in_progress_gets_done` (also `In_Progress`).
- `test_a_done_row_in_any_other_board_status_gets_no_mark`: one table over `todo`, `blocked`, `done`, `merged`,
  `canceled`, `archived`.
- `test_a_row_that_is_not_done_gets_no_mark`: `started`, `escalated`, `stopped`, `pending`, each over `todo` and
  `in_progress`.

Tests, service, on the wired board and store:
- `test_finish_writes_done_over_in_progress_and_records_the_notice`: the card and, by the roll-up, its story read
  `done`; the warning is `re-applied the mark 'done' on <card>: the board said 'in_progress'`.
- `test_finish_leaves_a_built_card_a_person_set_to_todo`: nothing written, `[]`.
- `test_finish_a_second_time_writes_and_records_nothing`.
- `test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked`.
- `test_finish_of_a_story_the_run_does_not_hold_reads_no_card`.

Must not change: `missing_marks`, `MarkRepairService.repair` and their tests.

Estimate: 30 lines of code, 80 of tests.

### Card 3.2: runs: a run that ends clean catches the board up

Goal: F3.1 to F3.5 (spec 5.2).

Files:
- `unlit/modules/runs/application/services/milestone_engine_service.py`
- `tests/modules/runs/application/services/test_milestone_engine_end.py` (new)

Contract, in `MilestoneEngineService.run`, after the answers for a cancel, an escalation, a pause and a refused
board, and before the answer of a story run and before Integrate; one call on a worker thread, as the start flush:
- The run is loaded. For each of its story rows but `integrate` and `bases`, in row order:
  `marks.finish(story id, the ids of its rows recorded done, pre.root, run_id=pre.run_id)`. An `Exception` of one
  story is the warning `could not repair the marks of story <story id>: <type name>: <message>`, and the next story
  is still tried.
- Then one `comments.flush(pre.root, card_ids=...)` over `milestone_card_ids` of the plan in force, the list the
  start flush is given.
- The warnings of both are added to the run's warnings, a text already there not twice. They are in the report of
  a `done` run and of an Integrate escalation alike.
- A run the store does not hold makes no mark and still flushes.

Tests, whole runs (the board locked as the brief's probe `p3` locks it, with `_BUSY_TIMEOUT` set short by
`monkeypatch`):
- `test_a_mark_missed_under_a_locked_board_is_written_before_integrate`: the lock is held while `a1` ends and let
  go while `b1` is built. The run ends `done`; `a1` and story A read `done`; the done comment of `a1` is `posted`;
  the report holds `re-applied the mark 'done' on <a1>: the board said 'in_progress'`; when Integrate's first git
  call runs, `a1` already reads `done`.
- `test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo`: nothing is written on it, and no warning
  names it (F3.2).
- `test_a_story_run_that_ends_clean_writes_its_missed_mark`.
- `test_a_board_still_locked_at_the_end_leaves_warnings_and_the_run_done`: the report holds the repair's warning
  once and the comment's second failed attempt; the comment is still `pending`.
- `test_a_run_that_ends_escalated_makes_no_end_pass`: no `show` of a built card after the lanes ended.

The one existing test that may change: a test that keeps the board down to the end of a run that ends `done` and
asserts the report's exact warnings gains the end flush's warning (`... not posted (attempt 2 of 3), will retry:
...`). Add that text to the list the test expects, name the test in the commit, and change nothing else in it. Any
other change of an existing test's answer is a finding.

Must not change: the lane's repair; the start flush; `_board_caught_up`; what a run that ends any other way does.

Estimate: 30 lines of code, 85 of tests times 1.6: 165.
Split: the code and the first three tests; then the last two.

### Card 3.3: docs: the README on a mark the board missed

The sentence of spec 5.5.

---

## Story 1: a card built again on a branch that holds foreign work

### Card 1.1: runs: the branches a branch of the plan stands on

Goal: F1.2 as a pure function. Nothing calls it yet.

Files:
- `unlit/modules/runs/application/logic/stack_geometry.py`
- `tests/modules/runs/application/logic/test_stack_geometry.py` (add)

Contract:
- `stands_on(branch: str, stories: Sequence[StoryPlan], prefix: str, base_branch: str) -> frozenset[str]`: the
  branches `branch` stands on in the plan of `stories`. The branch of a subtask (`subtask_branch`) stands on its
  base by `stack_bases` and on what that stands on. The merged base of a story whose root is `merged` stands on
  `base_branch` and on the tip of each of its blockers in the plan, and on what those stand on. `base_branch`, and a
  branch the plan does not hold, stand on nothing. `branch` is never in its own answer. Run
  `assert_no_blocker_cycles` first; a cycle raises `story_root`'s `DependencyCycleError`. No argument is changed.

Tests:
- `test_the_base_branch_stands_on_nothing`
- `test_a_card_stands_on_every_card_before_it_and_on_the_base`
- `test_the_first_card_of_a_blocked_story_stands_on_the_blocker_s_whole_stack`
- `test_a_merged_base_stands_on_the_base_and_on_every_blocker_s_stack`
- `test_a_card_on_a_merged_base_stands_on_it_and_on_what_it_stands_on`
- `test_a_story_with_one_blocker_has_no_merged_base_to_stand_on` (its `base-<story>` name stands on nothing)
- `test_a_card_with_a_branch_of_its_own_is_found_by_that_branch`
- `test_a_branch_the_plan_does_not_hold_stands_on_nothing`
- `test_no_branch_stands_on_itself`: over every branch of a plan of three stories.

Estimate: 30 lines of code, 65 of tests.

### Card 1.2: runs: a card to build again must stand on what its branch was cut from

Goal: F1.1, F1.3, F1.4 (spec 3.2), with the two texts of spec 3.4, word for word.

Files:
- `unlit/modules/runs/application/logic/built_work.py`
- `tests/modules/runs/application/logic/test_built_work.py` (add)

Contract, added to the docstring of `built_work_problems` as rule 8, judged for a card no rule from 1 to 7 named:
- The card is a subtask of `census` that is open, not in `elsewhere`, and whose row `has_begun`, `done` or not,
  under any story row but `integrate`.
- Its plan's base is `stack_bases` of its census story with `run.branch_prefix` and `run.base_branch`.
- No text when the plan's base is the row's `base_branch`, or `stands_on(the plan's base, ...)` holds it.
- Else the first text of spec 3.4 for a row that is `done`, the second for any other row. The text stands where
  rule 5 would have put one for a `done` row, and where rule 6 would have for any other.

Tests: one table, `test_a_card_to_build_again_must_stand_on_what_its_branch_was_cut_from`, a row per case, each
with the whole list of texts expected:
- `first-card-after-a-deleted-built-card`: way a of spec 3.1, the first text.
- `first-card-of-a-story-unblocked-since`: way b, the first text.
- `later-card-after-a-deleted-built-card`: way c, the first text.
- `started-card-of-a-story-unblocked-since`: a row `escalated`, the second text.
- `merged-base-given-up-for-one-blocker`: the row says `base-<story>`, the plan says the blocker's tip: refused.
- `blocker-story-gained-a-card`: board d, no text.
- `new-edge-onto-a-started-story`: board e, no text.
- `second-blocker-gives-a-merged-base`: board f, no text.
- `same-base`: no text.
- `finished-card`: the card reads `done`, its base moved: no text.
- `card-not-begun`: a `pending` row with no phase: no text.
- `card-in-play-elsewhere`: rule 1's text alone.
- `an-earlier-rule-names-the-card`: rule 6's text alone.
- `rows-of-integrate`: no text.

Must not change: the texts of rules 1 to 7 and every existing row of the file's tables.

Stop if: an existing test of `built_work_problems`, of the preflight or of a whole run changes its answer: a board
that worked is now refused, and that is a finding about the rule.

Estimate: 40 lines of code, 95 of tests.

### Card 1.3: tests: whole runs with a card built again

Goal: the three ways in are refused in a live run and by a resume; the board that worked still works.

Files:
- `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` (new)

Tests, built as the brief's probes `test_p1` and `test_p1b` are:
- `test_a_built_first_card_set_back_after_the_card_before_it_was_deleted_is_refused_until_it_is_done_again`: one
  `board_change_refused` with the first text; the pause between two reads sets the card `done` again; the run ends
  `done`; the card was implemented once; no review escalated.
- `test_a_built_first_card_of_a_story_unblocked_since_is_refused`.
- `test_a_built_later_card_set_back_after_the_card_before_it_was_deleted_is_refused`.
- `test_a_resume_of_the_refused_board_answers_the_same_text_and_records_nothing`: the run ends `escalated` on the
  refused board; `unlit resume` raises `CardShapeError` whose text is `built work: ` and the same text; the card's
  row still holds the base it had (F1.5).
- `test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again`: board d ends `done`, the card
  is implemented a second time, and the commits between its new base and its branch are its own.

Stop if: the fourth test finds a row changed. Then a refused plan records something, and F1.5 does not hold.

Estimate: 90 lines of tests times 1.6: 145.

### Card 1.4: docs: the README on a built card set back

The rows of spec 3.7.

---

## Story 2: comments after a kill

### Card 2.1: runs: a resume posts the comments of its run's own cards

Goal: F2.1, F2.2, F2.4 (spec 4.2).

Files:
- `unlit/modules/runs/application/logic/milestone_card_ids.py`
- `unlit/modules/runs/application/services/milestone_engine_service.py`
- `tests/modules/runs/application/logic/test_milestone_card_ids.py` (add)
- `tests/modules/runs/application/services/test_milestone_engine_comments.py` (new)

Contract:
- `milestone_card_ids(milestone_id, stories, recorded: Run | None = None)`: as today, then, for a `recorded` run,
  the card of each of its story rows but `integrate` and `bases`, followed by the cards of that story's subtask
  rows, in row order. A card already listed is not repeated.
- The start flush of `MilestoneEngineService.run` passes `pre.resumed`. It stays one flush.
- When card 3.2 has landed, its end flush passes the run it loaded, in the same card, with one more test:
  `test_the_end_flush_covers_a_story_canceled_during_the_run`.

Tests, logic:
- `test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s`
- `test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place`
- `test_the_rows_of_integrate_and_of_bases_add_nothing`
- `test_without_a_recorded_run_the_list_is_the_plan_s`

Tests, whole runs:
- `test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume`: the brief's `p2`; after the
  resume no row of the outbox is `pending`, and the card holds its comments once each.
- `test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt`: the resume ends `done`,
  the report holds `... not posted (attempt 1 of 3), will retry: ...` once, the row is `pending` with one failure.

Must not change: `CommentOutboxService`; the number of flushes at the start (one).

Estimate: 12 lines of code, 30 of unit tests, 40 of whole-run tests times 1.6: 105.

### Card 2.2: runs: a card recorded done with no done comment gets a short one

Goal: F2.3 (spec 4.2) with the text of spec 4.4.

Files:
- `unlit/modules/runs/application/logic/comments.py`
- `unlit/modules/runs/application/logic/late_done_comments.py` (new)
- `unlit/modules/runs/application/services/milestone_engine_service.py`
- `tests/modules/runs/application/logic/test_comments.py` (add)
- `tests/modules/runs/application/logic/test_late_done_comments.py` (new)
- `tests/modules/runs/application/services/test_milestone_engine_comments.py` (add)

Contract:
- `compose_done_late(*, run_id: str, card_id: str, branch: str) -> Comment`: the body of spec 4.4, rendered as
  `compose_done` renders, under the key `compose_done` gives the same run and card.
- `late_done_comments(run: Run, root: CardNode, plan: Census) -> list[Comment]`: `compose_done_late` for each
  subtask row of `run` that is `done`, under a story row other than `integrate` and `bases`, whose card is a card
  of the tree `root` at any depth and is not a remaining subtask of `plan`; in row order, with the row's branch. No
  argument is changed.
- `MilestoneEngineService.run`, for a resumed run only: each comment of `late_done_comments(pre.resumed,
  pre.milestone_card, pre.plan)` is queued through `CommentOutboxService.enqueue` at the clock's now, before the
  start flush. A fresh run queues nothing.

Tests, logic:
- `test_the_short_done_comment_says_the_branch_and_where_the_details_are` (the exact body)
- `test_the_short_done_comment_has_the_done_comment_s_key`
- `test_a_done_row_of_a_card_on_the_board_gets_a_short_comment`
- `test_a_done_row_the_plan_builds_again_gets_none`
- `test_a_done_row_of_a_card_no_longer_on_the_board_gets_none`
- `test_a_done_row_of_a_canceled_card_still_on_the_board_gets_one`
- `test_a_row_that_is_not_done_and_the_rows_of_integrate_and_bases_get_none`

Tests, whole runs:
- `test_a_card_recorded_done_before_its_comments_were_queued_gets_the_short_comment_at_the_resume`: the run is
  killed at the lane's first read of the board after the walk of `a1` returned; the resume ends `done`; `a1` holds
  one comment, the short one.
- `test_a_card_that_has_its_done_comment_gets_no_second_one`: a run paused after `a1` and resumed; `a1` holds one
  done comment, the full one.

Stop if: the first whole-run test cannot place the kill between the walk's row and the lane's queue without
replacing code of `unlit` itself: report it, do not fake the walk.

Estimate: 35 lines of code, 55 of unit tests, 45 of whole-run tests times 1.6: 160.
Split: `compose_done_late`, `late_done_comments` and their tests; then the engine and the whole-run tests.

### Card 2.3: docs: the README on comments after a kill

The rows of spec 4.6.

---

## Story 4: the SQL client

Every card of this story changes `unlit/infra/sql/client.py` and fixes the board's database and `runs.db` at once
(spec 6.5). The tests go where `xarch where` puts a test of that file; the two existing files are
`tests/modules/board/adapters/test_sql_client_side_files.py` and `test_sql_client_threads.py`. Helpers those files
hold (`another_process_writes`, `side_files`, `Worker`, `answered`, `in_a_child`) are imported, not copied; when a
guard refuses the import, move them to a helper module beside the tests and say so.

### Card 4.1: infra: a thread closes only its own connection, and a lost write is loud

Goal: F4.1 to F4.5 (spec 6.2). The two halves ship in one card: closing by thread without the loud check would
turn a failure into a silent lost commit.

Files:
- `unlit/infra/sql/client.py`
- `tests/modules/board/adapters/test_sql_client_stale.py` (new)

Contract:
- `LostWriteError(sqlite3.ProgrammingError)`, its text the one of spec 6.2.
- `connect()`: at an outermost entry, a connection whose side files were replaced is closed by this thread, without
  the checkpoint, forgotten, and a fresh one opened, after the warning of today. No other thread's connection is
  closed and `close_all` is not called; every other connection of the client is told once not to checkpoint when
  it closes (F4.2a). At an outermost exit without an error, when the connection's
  `total_changes` rose inside the block and its side files were replaced, `LostWriteError` is raised after the
  rollback of an open transaction; the thread's next `connect()` opens a fresh connection.
- The ids of the side files a connection was opened with are kept with the connection. A connection of an ended
  thread is closed with the checkpoint, as today, unless its side files were replaced: then without.
- `close()`, `close_all()`, `close_every_connection()`, `leave_inherited_connections()` and `peek()` keep their
  contract. The class docstring says what a thread does about replaced side files, in place of "closes the
  connections of every thread".

Tests:
- `test_a_thread_whose_side_files_were_replaced_closes_only_its_own_connection`: two threads hold a connection, the
  files are removed and another process writes; the first thread's next block has a new connection, and the second
  thread's connection object still answers a statement.
- `test_the_other_thread_reopens_at_its_own_next_block_and_sees_what_was_written`
- `test_a_thread_inside_a_block_is_not_closed_under_it`: the second thread is held inside a block while the first
  reopens; its block ends without `ProgrammingError`.
- `test_a_block_that_wrote_to_replaced_side_files_raises_lost_write`: the exact text, and another process does not
  see the row.
- `test_a_block_that_only_read_raises_nothing`
- `test_a_block_that_wrote_and_raised_keeps_its_own_error`
- `test_a_block_that_wrote_with_its_side_files_in_place_raises_nothing`
- `test_a_nested_block_is_judged_when_the_outermost_one_ends`
- `test_the_next_block_after_a_lost_write_opens_a_fresh_connection_and_its_write_is_kept`
- `test_an_ended_thread_s_connection_on_replaced_side_files_closes_without_removing_the_new_ones`: the ids of the
  database's side files are the same before and after.
- `test_a_lost_write_is_a_programming_error`
- `test_a_stale_connection_of_another_thread_closed_later_leaves_the_new_side_files_and_rows`: after the first
  thread noticed, the second thread's old connection is closed directly; the ids of the database's side files are
  unchanged and another process still reads every row (F4.2a).

Must not change: both existing test files of the client, and `tests/modules/runstore/adapters/` as a whole.

Stop if: an existing test of the client fails. Three of them replace `SqliteClient._side_file_ids` to act right
after a connection is registered: its first call in `_open` must stay where it is. Or the F4.2a test passes with
the `setconfig` call removed: then the hazard it guards is not real as the spec describes it; report that and
leave the call out.

Estimate: 50 lines of code, 125 of tests: 175.
Split: the lost-write check and its six tests first, which is right by itself; then the closing by thread. Never
the other way round.

### Card 4.2: infra: no fork while another thread holds a connection

Goal: F4.6, F4.7 (spec 6.3).

Files:
- `unlit/infra/sql/client.py`
- `unlit/infra/process_fork.py`
- `tests/modules/board/adapters/test_sql_client_fork.py` (new)

Contract:
- `ForkWithLiveConnectionsError(RuntimeError)`, its text the one of spec 6.3, naming the first such thread and
  path found.
- `close_for_fork() -> None`: every client is looked at first. When a live thread other than the caller holds a
  connection of any client: raise, with no connection of any client closed. Else, for every client: close the
  calling thread's connection and the connections of ended threads; the caller's next `connect()` opens a fresh
  one.
- `fork_session` calls `close_for_fork()` where it called `close_every_connection()`, before the pipe is made; its
  docstring says so. `close_every_connection` stays, with its test.

Tests:
- `test_closing_for_a_fork_closes_the_caller_s_connection_and_those_of_ended_threads`
- `test_a_live_thread_that_holds_a_connection_refuses_the_fork_and_nothing_is_closed`: the exact text; the caller's
  own connection still answers.
- `test_a_live_thread_that_closed_its_connection_does_not_refuse`
- `test_the_second_client_s_live_thread_refuses_before_the_first_client_is_closed`
- `test_fork_session_refuses_before_a_child_exists`: with such a thread, `fork_session` raises, the log is empty
  and the process has no child to wait for.
- `test_a_fork_beside_threads_that_hold_no_connection_goes_on`: a real child runs its body.

Must not change: `tests/architecture/test_one_fork_site.py`; the existing tests that fork.

Stop if: an existing test that calls `fork_session` now meets the refusal: it forks with a live connection
elsewhere, which is the state this card refuses. Report it; do not change the test. Or `xarch check --strict`
reports `close_all` or `close_every_connection` as named by nothing: report what it says.

Estimate: 28 lines of code, 55 of tests, 20 of them with a real child, times 1.6: 115.

### Card 4.3: infra: side files replaced while a connection opens

Goal: F4.8, F4.9 (spec 6.4). The least needed card of the plan; leaving it out leaves today's behaviour.

Files:
- `unlit/infra/sql/client.py`
- `tests/modules/board/adapters/test_sql_client_stale.py` (add)

Contract:
- `_open`: the ids of the side files are read by a module function right after the migrations ran, and by
  `_side_file_ids` after the connection is registered, as today. When the first reading named a file and the two
  differ: the warning of spec 6.4, the connection closed without the checkpoint and forgotten, and the opening
  made again. After three such openings in a row: `sqlite3.OperationalError` with the text of spec 6.4.
- `_CLIENTS` is read and changed under one module lock; the at-fork hook of the child replaces that lock before it
  reads.

Tests:
- `test_side_files_replaced_while_a_connection_opens_are_noticed_and_it_opens_again`: `monkeypatch` on `_register`
  replaces the files once, before it registers; the block gets a connection that sees another process's row, and
  the warning is logged once.
- `test_side_files_that_first_appear_while_a_connection_opens_are_no_replacement`
- `test_side_files_replaced_at_three_openings_in_a_row_raise`: the exact text, and no connection stays registered.
- `test_a_client_made_while_every_client_is_closed_breaks_nothing`
- `test_a_forked_child_does_not_wait_for_the_lock_of_the_clients`: the fork is made while another thread holds the
  lock; the child answers through a pipe.

Stop if: `test_a_thread_whose_connection_is_closed_as_it_opens_opens_a_fresh_one_next` or one of the two tests
after it fails: the early reading went through `_side_file_ids`.

Estimate: 35 lines of code, 60 of tests, 15 of them with a real child, times 1.6: 110.

---

## What no card does

Spec section 8, and: no card for item 5 of the SQL client's list (spec 6.6: nothing in it can happen today); no
card for a run already escalated by fault 1 (spec 3.5: a README row in card 1.4).
