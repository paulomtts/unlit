# Five small faults: plan

**Goal:** five faults found while the live board landed are closed, each by a refusal with a clear text or by one
more pass of code that exists.

**Spec:** `docs/superpowers/specs/2026-12-30-small-faults-design.md`, third draft (requirements F1.1 to F5.4). Read
the section of the fault before any of its cards. Where this plan and the spec differ, the spec is right: stop and
say so.

**Shape:** five stories, 7 cards, about 1,120 lines of code and tests. No story needs another: any of them can be
left out, in any combination. Each story's README change is in its code card. The reopening of the SQL client is
designed (spec 6.2) and **not to be built now**: its two cards are the appendix, not part of this plan's list.

**When:** after the slot line (milestone `ca745332`) has landed on `dev`. Cut every card from that `dev`.

## Rules for every card

- Gates, all green after every card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines, code and tests together; README lines are not counted. Every estimate holds the
  factor 1.6 for its whole-run tests and its tests with real processes. A card at 160 or above names its split; a
  card that passes 300 stops and splits there.
- Before creating a file run `uv run xarch where <path>`. Fix what `xarch check` reports by its `fix:` line. When a
  guard still refuses, or its fix asks for a change outside the card, **stop and escalate**. Never loosen the
  profile, a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Tests run real code; only the edges are faked. Where a card says `monkeypatch`, it replaces one method of a real
  object for one test, as the existing tests of that file do. Files only under `tmp_path` or the sandbox of
  `tests/fakes/edges.py`; never the real data folder. No test sleeps or asserts on the wall clock; a thread or a
  child process is held and let go through events and pipes.
- A use case's test is one Given / When / Then table, every row a `pytest.param` with an `id`.
- Each card says which of its tests pass already today. Those are guards against a fix that does too much; write
  them first and see them pass before the code changes. Every other named test must fail before the card's code.
- **No existing test is edited**, except where a card names the file and says "add". No card needs an existing
  test to change its expected answer. An existing test that fails is a finding: stop and report it, do not adapt the test.
- **Not changed by any card:** the shape of anything in `runs.db` or the board's database; every command, option,
  event kind and exit code; `tests/recordings/`; the files the slot line's plan changes, the README aside.

## Order of the faults

By how likely the fault is, times the harm when it happens.

| # | Story | Likely | Harm | Why here |
|---|---|---|---|---|
| 1st | 5: a suite's memory counted too low | Measured: 31% of the claims since 12-28, on every full day. | A suite starts with about 1 GB less room than it needs, exactly when memory is short. | The only fault that happens daily; a small fix. |
| 2nd | 3: a mark unwritten after a lock | Needs another process to hold the board's database for 10 s as a card ends: rare, on the busiest file of the machine. | Silent and lasting: a `done` run leaves a card `in_progress`, nothing repairs it, the next run reads it as open. | Wrong state with no way back and no word. |
| 3rd | 1: a built card built again on foreign work | Needs a person to set a built card back and change what stands before it. Rare, but the README invites it. | The run ends `escalated`, every resume repeats it, the text says "do NOT re-run". No work is lost. | Loud and blocking, with a way out by hand. |
| 4th | 2: comments of a card that left the plan | Needs a kill during a post under a canceled story. | A comment is missing. Work and statuses are right. | Rare; information only. |
| 5th | 4: no fork beside a live connection | No path reaches it today (spec 6.1). | A lost write or a hung child, if a later change makes a path. | A tripwire that keeps the one known cause of replaced side files closed. |

## Cards

| Card | Title | Estimate | Blocked by |
|---|---|---|---|
| 5.1 | resources: a class's cost rises at once and falls slowly | 125 | none |
| 3.1 | runs: the marks a finished run may write | 110 | none |
| 3.2 | runs: a run that ends clean catches up the cards it built | 230 | 3.1 |
| 1.1 | runs: a plan that would build a built card again on a base that does not hold its branch's is refused | 205 | none |
| 1.2 | tests: whole runs with a built card set back | 230 | 1.1 |
| 2.1 | runs: a resume posts the comments of its run's own cards | 105 | none |
| 4.2 | infra: no fork while another thread holds a connection | 220 | none |

A card is blocked only by cards of its own story.

Files that two stories edit, in different places: `milestone_engine_service.py` (3.2 at the end of `run`, 2.1 at
its start) and `README.md`. Built in one milestone, chain the stories in the order above so no lane merges these
files; nothing in one needs the other.

---

## Story 5: the cost of a class

### Card 5.1: resources: a class's cost rises at once and falls slowly

Goal: F5.1 to F5.4 (spec 7.2), and the README sentence of spec 7.6.

Files:
- `unlit/modules/resources/domain/limits.py`
- `unlit/modules/resources/application/logic/step_cost.py`
- `unlit/modules/resources/application/ports/step_costs.py`
- `unlit/modules/resources/adapters/runstore_step_costs.py`
- `unlit/modules/resources/application/services/machine_service.py`
- `tests/modules/resources/application/logic/test_step_cost.py` (add)
- `tests/modules/resources/adapters/test_runstore_step_costs.py` (add)
- `tests/modules/resources/application/test_show_resources.py` (add)
- `README.md`, "Resources", paragraph **Costs** only

Contract:
- `COST_LONG_WINDOW = 500` and `COST_LONG_PERCENT = 95`, each with a docstring.
- `settled_cost(uses: Sequence[StepUse], default: int) -> int`: `default` for fewer than `COST_MINIMUM` uses; else,
  of the `n` needs sorted ascending, the one at rank `ceil(COST_LONG_PERCENT * n / 100)` (1-based).
- `StepCosts.settled(self, kind: SlotKind) -> tuple[StepUse, ...]`: the newest `COST_LONG_WINDOW` measured steps of
  the class, newest first; `()` when none is recorded or the store refuses.
- `RunstoreStepCosts.settled`: as `recent`, asking `ShowStepCosts(kind, COST_LONG_WINDOW)`.
- `MachineService.costs()`: for each class, the larger of `class_cost(recent(kind), default)` and
  `settled_cost(settled(kind), default)`, read at every call.

Tests, logic:
- `test_twenty_give_the_nineteenth_smallest`
- `test_five_hundred_give_the_four_hundred_and_seventy_fifth_smallest`
- `test_fewer_than_the_minimum_give_the_default_for_the_long_window_too`

Tests, adapter:
- `test_the_settled_costs_are_the_newest_five_hundred_the_store_shows`: asks `ShowStepCosts("gate", 500)`.
- `test_a_refusing_store_gives_no_settled_costs`

Tests, in `test_show_resources.py`, rows written with `write_step_costs`, the view's `costs` read:
- `test_a_cost_that_fell_in_the_newest_fifty_is_held_by_the_long_window`: 450 suites that need 5,000 MiB, then 50
  that need 4,000: the gate cost is 5,000 (today's rule gives 4,000).
- `test_ten_heavy_steps_among_the_newest_fifty_count_at_once`: 490 suites of 2,000 MiB, then 10 of 5,000: 5,000.
- `test_twenty_six_heavy_steps_of_five_hundred_hold_the_cost_and_twenty_five_do_not`: one table of two rows.
- `test_fewer_steps_than_the_long_window_are_judged_on_all_of_them`: 60 suites.
- `test_the_agent_cost_takes_the_larger_too`

Guard that passes today: `test_ten_heavy_steps_among_the_newest_fifty_count_at_once` (the cost must go on rising
at once). `test_the_agent_cost_takes_the_larger_too` must be written so that it fails today.

Must not change: `class_cost`, `need_mb` and the existing tests of `test_step_cost.py`; `StepCosts.recent` and the
two existing tests of the adapter; `ShowStepCosts` and the reader's query.

Stop if: an existing test of `ClaimSlot`, `ReleaseSlot` or `ShowResources` changes its answer.

Estimate: 35 lines of code, 90 of tests.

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
  same warnings, the same notices `mark_repaired` and `mark_not_repaired`, the same errors, safe to repeat. Only
  the cards of `subtask_ids` are read.

Tests, logic:
- `test_a_done_row_the_board_shows_in_progress_gets_done` (also `In_Progress`)
- `test_a_done_row_in_any_other_board_status_gets_no_mark`: `todo`, `blocked`, `done`, `merged`, `canceled`,
  `archived`.
- `test_a_row_that_is_not_done_gets_no_mark`

Tests, service, on the wired board and store:
- `test_finish_writes_done_over_in_progress_and_records_the_notice`: the card and, by the roll-up, its story read
  `done`; the warning is `re-applied the mark 'done' on <card>: the board said 'in_progress'`.
- `test_finish_leaves_a_built_card_a_person_set_to_todo`
- `test_finish_reads_no_card_it_was_not_given`: a `done` row of the story that reads `in_progress` and is not in
  `subtask_ids` stays `in_progress`.
- `test_finish_a_second_time_writes_and_records_nothing`
- `test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked`

Must not change: `missing_marks`, `MarkRepairService.repair` and their tests.

Estimate: 30 lines of code, 80 of tests.

### Card 3.2: runs: a run that ends clean catches up the cards it built

Goal: F3.1 to F3.5 (spec 5.2), and the README sentence of spec 5.5.

Files:
- `unlit/modules/runs/application/services/comment_outbox_service.py`
- `unlit/modules/runs/application/services/milestone_engine_service.py`
- `tests/modules/runs/application/services/test_comment_outbox_service.py` (add)
- `tests/modules/runs/application/services/test_milestone_engine_end.py` (new)
- `README.md`

Contract:
- `CommentOutboxService.flush_when_writable(self, repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]`: takes
  the board's write lock once and gives it back at once. A `BoardLockError` of that answers `[]`: no comment is
  read, posted or counted. Else it answers `flush(repo_dir, card_ids=card_ids)`. The lock is free again before
  `flush` takes it for the first comment.
- `MilestoneEngineService.run`, after the answers for a cancel, an escalation, a pause and a refused board, and
  before the answer of a story run and before Integrate; one call on a worker thread, as the start flush; nothing
  at all when no lane completed a card:
  - for each lane outcome that completed a card, in order: `marks.finish(outcome.story, outcome.completed,
    pre.root, run_id=pre.run_id)`. An `Exception` is the warning `could not repair the marks of story <story id>:
    <type name>: <message>`, and the next story is still tried;
  - then one `comments.flush_when_writable(pre.root, card_ids=<every card the lanes completed>)`. An `Exception` is
    the warning `could not post the queued comments of the finished cards: <type name>: <message>`;
  - the warnings are added to the run's warnings, a text already there not twice. A `BaseException` that is not an
    `Exception` propagates.

Tests, outbox service:
- `test_a_refused_write_lock_skips_the_flush_and_counts_nothing`
- `test_a_free_write_lock_flushes_as_flush_does`
- `test_the_write_lock_is_free_again_when_the_first_comment_is_posted`: the board's `write_lock` is entered twice
  for one pending comment, never one inside the other.

Tests, whole runs (the board's database locked as the brief's probe `p3` locks it, `_BUSY_TIMEOUT` set short by
`monkeypatch`):
- `test_a_mark_missed_under_a_locked_board_is_written_before_integrate`: the run ends `done`; `a1` and story A read
  `done`; the done comment of `a1` is `posted`; the report holds `re-applied the mark 'done' on <a1>: the board
  said 'in_progress'`; when Integrate's first git call runs, `a1` already reads `done`.
- `test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end`: the lane's own
  repair wrote its mark, so only the flush is left to do.
- `test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done`: `monkeypatch` makes the outbox's read
  raise once at the end; the run row is `done` and the report holds the warning of F3.4.
- `test_a_story_run_that_ends_clean_writes_its_missed_mark`
- `test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo`
- `test_a_card_an_earlier_process_of_the_run_built_is_not_touched`: a resumed run; a card with a `done` row from
  before the resume reads `in_progress` at the end, as another run building it would leave it: it stays
  `in_progress` and no `show` is made of it at the end.
- `test_the_end_flush_leaves_the_milestone_card_s_comment_alone`: a comment pending on the milestone card has the
  failures of the start flush and of the run-end post, and no third.
- `test_a_run_that_ends_escalated_makes_no_end_pass`

Guards that pass today: the last four (a person's `todo`, the earlier process's card, the milestone card's comment,
no end pass after an escalation). A fix that marks or flushes too much breaks them. The first four fail today.

No existing test changes. Two existing tests keep the board's write lock refused to the end of a `done` run and
assert the exact warnings: `test_the_warnings_are_one_list_start_flush_lanes_then_comments`
(`test_milestone_engine_service.py`) and
`test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` (`test_milestone_run_service.py`).
They pass unedited because the refused lock skips the flush (spec 5.5).

Must not change: `CommentOutboxService.flush`; the lane's repair; the start flush; `_board_caught_up`; what a run
that ends any other way does.

Stop if: one of the two tests above, or any other existing test, changes its answer.

Estimate: 40 lines of code, 30 of unit tests, 100 of whole-run tests times 1.6: 230.
Split: the outbox method, the engine and the first four whole-run tests; then the four guards.

---

## Story 1: a built card built again on a branch that holds foreign work

### Card 1.1: runs: a plan that would build a built card again on a base that does not hold its branch's is refused

Goal: F1.1 to F1.6 (spec 3.2), the text of spec 3.4, and the README rows of spec 3.7.

Files:
- `unlit/modules/runs/domain/census.py` (`ForeignCut`, beside `StackLink`)
- `unlit/modules/runs/application/logic/foreign_cuts.py` (new)
- `unlit/modules/runs/application/services/milestone_preflight_service.py`
- `tests/modules/runs/application/logic/test_foreign_cuts.py` (new)
- `tests/modules/runs/application/services/test_milestone_preflight_service.py` (add)
- `README.md`

Run `uv run xarch where` for both new files and `uv run xarch check --strict` before anything else is written: in
the review's sketch `ForeignCut` in `logic/` failed the check, which is why it is in `domain/census.py`.

Contract:
- `ForeignCut`: a frozen value with `card_id`, `branch` (the row's), `recorded` (the row's `base_branch`) and
  `planned` (the plan's base).
- `foreign_cuts(census: Census, run: Run, elsewhere: Collection[str]) -> list[ForeignCut]`: one per built card of
  spec F1.1 whose plan's base does not hold its recorded base by spec F1.3, in the order of `run.stories` and their
  rows. A row that is `started`, `stopped` or `escalated`, and a `pending` row with no phase, is never judged.
  Bases are those of `stack_bases` with `run.branch_prefix` and `run.base_branch`. Branches are matched by their
  last 8 characters. The walk down from a plan's base ends at a branch it has seen. No argument is changed.
- `foreign_cut_text(cut: ForeignCut) -> str`: the text of spec 3.4, word for word.
- `MilestonePreflightService._plan`, for a resumed run without a story, after `built_work_problems` answered
  nothing and before the `stack:` checks: `CardShapeError` whose text is `built work: ` and `foreign_cut_text` of
  each of `foreign_cuts(plan, resumed, outside)`, joined by `; `. No git is read for it. The docstring of
  `preflight` gains the refusal, in its order.

Tests, logic: one table, `test_the_built_cards_a_plan_would_build_again_on_a_base_that_does_not_hold_their_branch_s`,
with the builders of `test_built_work.py`, each row with the whole list expected:
- `first-card-after-a-deleted-built-card` (way a), `first-card-of-a-story-unblocked-since` (b),
  `later-card-after-a-deleted-built-card` (c): one cut each.
- `the-card-now-before-it-was-built-elsewhere` (g): the plan puts `b1` on A's tip, `b1`'s row says `main`; `c1`,
  cut from A's tip, is a cut. With the plan's base in place of the recorded one this row would be empty.
- `a-built-card-taken-up-again-and-not-started`: a `pending` row with a phase is judged as a `done` one.
- `merged-base-given-up-for-one-blocker`, `blocker-merged-into-the-base-and-archived`: a cut each.
- `blocker-story-gained-a-card` (d), `new-edge-onto-a-story` (e), `second-blocker-gives-a-merged-base` (f),
  `same-base`: none.
- `a-branch-under-an-older-title-is-the-same-card`: the row's base ends with the short id of the plan's base: none.
- `a-started-card`, `a-stopped-card`, `an-escalated-card`: each on the board of way a, none (row s of spec 3.1).
- `finished-card`, `card-not-begun`, `card-in-play-elsewhere`, `rows-of-integrate`: none.
- `rows-that-name-each-other`: the walk ends.

And `test_the_text_names_the_card_its_branch_and_both_bases`: the exact text.

Tests, preflight, added to its table of refusals:
- `a-built-card-built-again-on-a-base-that-does-not-hold-its-branch-s`: the `built work: ` text.
- `built-work-texts-come-alone`: a board with a side-by-side fault and such a card answers the side-by-side text
  alone (F1.5).
- `a-fresh-run-and-a-resumed-story-run-make-no-such-check`

Guards that pass today: the rows that expect no cut pass against an empty function; they are there against a rule
that refuses too much. The three rows for a started, stopped and escalated card are the ones a wrong fix breaks.

Must not change: `built_work.py` and `test_built_work.py`, not by one line.

Stop if: an existing test of the preflight or of a whole run changes its answer: a board that worked is now
refused. Report the board; it is a finding about the rule.

Estimate: 70 lines of code, 135 of tests: 205.
Split: `ForeignCut`, the walk and the logic table; then the preflight, its tests and the README.

### Card 1.2: tests: whole runs with a built card set back

Files:
- `tests/modules/runs/application/services/test_milestone_rebuilt_card.py` (new)

Tests, built as the brief's probes `test_p1` and `test_p1b` are:
- `test_a_built_first_card_set_back_after_the_card_before_it_was_deleted_is_refused_until_it_is_done_again` (a): one
  `board_change_refused` with the text; the pause between two reads sets the card `done` again; the run ends
  `done`; the card was implemented once.
- `test_a_built_first_card_of_a_story_unblocked_since_is_refused` (b)
- `test_a_built_later_card_set_back_after_the_card_before_it_was_deleted_is_refused` (c)
- `test_a_built_card_put_after_a_card_that_was_built_elsewhere_is_refused` (g)
- `test_a_built_card_set_back_while_its_blocker_was_merged_into_the_base_and_archived_is_refused`: paused, A
  archived, the built `b1` set `todo`, resumed: the resume raises the `built work: ` text (spec 3.6).
- `test_a_resume_of_the_refused_board_answers_the_same_text_and_records_nothing`: the row still holds its base
  (F1.6).
- `test_a_built_card_set_back_while_its_blocker_story_gained_a_card_is_built_again` (d): `done`; the commits
  between its new base and its branch are its own.
- `test_a_card_paused_in_hand_goes_on_after_the_card_before_it_was_deleted`: a started card on the board of way a:
  the resume ends `done` (row s).

Guards that pass today: the last two. Board d and the started card end `done` before the fix and must after; the
first six fail today (the plan is accepted and the review blocks).

Stop if: the sixth test finds a row changed: a refused plan then records something, and F1.6 does not hold.

Estimate: 144 lines of tests times 1.6: 230.
Split: the five refusals; then the resume and the two guards.

---

## Story 2: comments of a card that left the plan

### Card 2.1: runs: a resume posts the comments of its run's own cards

Goal: F2.1 to F2.3 (spec 4.2), and the README sentence of spec 4.4.

Files:
- `unlit/modules/runs/application/logic/milestone_card_ids.py`
- `unlit/modules/runs/application/services/milestone_engine_service.py`
- `tests/modules/runs/application/logic/test_milestone_card_ids.py` (add)
- `tests/modules/runs/application/services/test_milestone_engine_comments.py` (new)
- `README.md`

Contract:
- `milestone_card_ids(milestone_id, stories, recorded: Run | None = None)`: as today, then, for a `recorded` run,
  the card of each of its story rows but `integrate` and `bases`, followed by the cards of that story's subtask
  rows, in row order. A card already listed is not repeated.
- The start flush of `MilestoneEngineService.run` passes `pre.resumed`. It stays one flush. The end flush of card
  3.2, when it is there, is not touched.

Tests, logic:
- `test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s`
- `test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place`
- `test_the_rows_of_integrate_and_of_bases_add_nothing`
- `test_without_a_recorded_run_the_list_is_the_plan_s`

Tests, whole runs:
- `test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume`: the brief's `p2`; after the
  resume no row of the outbox is `pending`.
- `test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt`

Guard that passes today: `test_without_a_recorded_run_the_list_is_the_plan_s`.

Must not change: `CommentOutboxService.flush`; the number of flushes at the start (one).

Estimate: 12 lines of code, 30 of unit tests, 40 of whole-run tests times 1.6: 105.

---

## Story 4: no fork beside a live connection

### Card 4.2: infra: no fork while another thread holds a connection

Goal: F4.8, F4.9 (spec 6.3). Stands alone.

Files:
- `unlit/infra/sql/client.py`
- `unlit/infra/process_fork.py`
- `tests/modules/board/adapters/test_sql_client_fork.py` (new; where `xarch where` puts a test of the client)

Contract:
- `ForkWithLiveConnectionsError(RuntimeError)`, its text the one of spec 6.3, naming the first such thread and
  path found.
- `close_for_fork() -> None`: as spec F4.8.
- `fork_session` calls `close_for_fork()` where it called `close_every_connection()`, before the pipe is made; its
  docstring says so. `close_every_connection` stays, with its test.

Tests (the helpers `Worker`, `answered`, `in_a_child` of `test_sql_client_threads.py` are imported, not copied;
when a guard refuses the import, move them to a helper module beside the tests and say so):
- `test_closing_for_a_fork_closes_the_caller_s_connection_and_those_of_ended_threads`
- `test_a_live_thread_that_holds_a_connection_refuses_the_fork_and_nothing_is_closed`: the exact text; the caller's
  own connection still answers.
- `test_a_live_thread_that_closed_its_connection_does_not_refuse`
- `test_the_second_client_s_live_thread_refuses_before_the_first_client_is_closed`
- `test_fork_session_refuses_before_a_child_exists`
- `test_a_fork_beside_threads_that_hold_no_connection_goes_on`: a real child runs its body.

Guards: no test of this card can pass today, because each names the new function.
`test_a_fork_beside_threads_that_hold_no_connection_goes_on` and
`test_a_live_thread_that_closed_its_connection_does_not_refuse` are the ones against a guard that refuses too much.

Must not change: `tests/architecture/test_one_fork_site.py`; the existing tests that fork.

Stop if: an existing test that calls `fork_session` now meets the refusal: report it, do not change the test. Or
`xarch check --strict` reports `close_every_connection` as named by nothing: report what it says.

Estimate: 28 lines of code, 55 of tests, 20 of them with a real child, times 1.6: 115; and about 105 for moving the test
helpers to a file of their own, `client_threads.py`, because `xarch` lets no test file import another: 220.

---

## Appendix: the reopening of the SQL client, not to be built now

These two cards are not part of the plan. They are kept so the design of spec 6.2 can be built without a new
plan when the warning `its -wal or -shm file was removed or replaced` shows in a log of a 0.4.0 or later process.
Card 4.1a is right by itself; 4.1b is blocked by 4.1a.

### Card 4.1a: infra: a block that wrote to replaced side files says so

Goal: F4.6 (spec 6.2).

Files:
- `unlit/infra/sql/client.py`
- `tests/modules/board/adapters/test_sql_client_stale.py` (new)

Contract:
- `LostWriteError(sqlite3.ProgrammingError)`, its text the one of spec 6.2.
- `connect()`: `total_changes` is read when an outermost block starts; a connection that is already closed then
  counts as 0. When it ends without an error, the
  connection is still the thread's and open, `total_changes` rose, and the side files the connection was opened
  with were replaced or removed: `LostWriteError`, after the rollback of an open transaction. Nothing else in
  `connect()` changes.

Tests:
- `test_a_block_that_wrote_to_replaced_side_files_raises_lost_write`: the exact text; another process does not see
  the row.
- `test_a_block_that_only_read_raises_nothing`
- `test_a_block_that_wrote_and_raised_keeps_its_own_error`
- `test_a_block_that_wrote_with_its_side_files_in_place_raises_nothing`
- `test_a_nested_block_is_judged_when_the_outermost_one_ends`
- `test_a_block_whose_connection_was_closed_under_it_is_not_judged`: `close_all` from another thread, as the
  existing tests do it; the block's own `ProgrammingError`, or none, and no read of `total_changes` that raises.
- `test_a_block_that_starts_on_a_closed_connection_reads_no_total_changes`
- `test_a_lost_write_is_a_programming_error`

Stop if: an existing test of the client fails.

Estimate: 20 lines of code, 70 of tests.

### Card 4.1b: infra: replaced side files are reopened with no thread inside a block

Goal: F4.1 to F4.5, F4.7 (spec 6.2).

Files:
- `unlit/infra/sql/client.py`
- `tests/modules/board/adapters/test_sql_client_stale.py` (add)

Contract:
- The client's lock becomes a condition. Under it: the count of threads inside an outermost block, and whether the
  door is shut. A forked child gets a new condition, a count of 0 and an open door.
- The ids of the side files a connection was opened with are kept beside it for as long as the client holds it.
- `connect()`, at an outermost entry: wait while the door is shut; compare the side files now with the ids of
  every connection held; when one differs, reopen as spec F4.3, or raise `StaleConnectionsError` as spec F4.5; then,
  under the lock, wait while the door is shut and count the thread in; only then take or open its connection. At
  the outermost exit the thread is counted out and the waiters are told, whatever the block raised. A nested entry
  does none of this.
- `StaleConnectionsError(sqlite3.OperationalError)`, its text the one of spec 6.2, `<seconds>` being the busy
  timeout.
- The class docstring says the rule of spec 6.2 in place of "closes the connections of every thread", and that a
  connection is to be used only inside its block.

Tests (threads held by events; the wait's length is `_BUSY_TIMEOUT`, set short by `monkeypatch` where a test lets
it run out):
- `test_a_thread_with_no_connection_does_not_open_beside_another_thread_s_stale_one` (F4.2)
- `test_the_reopening_waits_for_a_thread_inside_a_block_and_closes_nothing_under_it`
- `test_a_block_that_starts_while_the_door_is_shut_waits_and_gets_a_fresh_connection`
- `test_two_threads_that_notice_at_once_reopen_once`: one warning logged.
- `test_a_nested_block_neither_waits_nor_counts`
- `test_a_block_that_raises_is_counted_out`
- `test_the_wait_running_out_raises_and_opens_nothing`: the exact text; the stale connection is still held; the
  door is open again.
- `test_the_block_after_a_wait_that_ran_out_reopens_once_the_other_thread_left`
- `test_an_ended_thread_s_stale_connection_is_closed_with_the_others_and_the_new_side_files_stay`
- `test_a_row_committed_after_the_reopening_is_read_by_another_process`: the loss the review showed.
- `test_a_forked_child_starts_with_the_door_open_and_nobody_inside`: a real child.

Must not change: both existing test files of the client, and `tests/modules/runstore/adapters/` as a whole.

Stop if: an existing test of the client fails; three of them replace `SqliteClient._side_file_ids` to act right
after a connection is registered, and its first call in `_open` must stay there. Or the tenth test fails with the
reopening in place: the rule of spec 6.2 is then not enough; report it and build nothing more.

Estimate: 70 lines of code, 140 of tests, 15 of them with a real child: 220.
Split: the count and the door, which nothing shuts yet, with the tests of counting; then the comparison and the
reopening.

---

## What no card does

Spec section 8. In short: comments lost before they are queued; a run already escalated by fault 1 (a README row
in card 1.1); a started card (it goes on from its checkpoint); the reopening of the SQL client (appendix); items
2, 4 and 5 of the SQL client's list; the reader of `DbRunStore`.
