# Live board 3: a running milestone follows its board

Date: 2026-12-28. Status: proposed. The owner approved the four behaviours of section 1.
Plan: `docs/superpowers/plans/2026-12-28-live-board-3.md`.

This file is the design of 2026-12-27 (`docs/live-board-2-spec`, file
`docs/superpowers/specs/2026-12-27-live-board-2-design.md`, fourth version) corrected against `dev` at `35b0a131`.
The copy as it was cut is commit `a7a58816` of this branch. Its 49 cards are
`/home/mtts/.claude/afk/live-board-2/proposal.json`; where a card corrected the design, this file takes the card.

**How it was checked.** Every claim about the code was read in the code at `35b0a131`. Nothing was run for this
revision: no test, no prototype, no `unlit` command that writes. What the design of 2026-12-27 proved by prototypes
was proved on `df2f3caf`, 125 commits ago; section 10 says what that evidence is still worth. `dev` is now
`22bb375f` (release 0.4.0); it differs from `35b0a131` in three version lines only.

An independent review of the first corrected version (commit `f61bf8b5`) found four major faults and some minor
ones, and a re-check of the second (commit `23686ddf`) found eight more points. Each was verified in the code and
none was refuted; the two lists at the end of the next section say what became of each. Where an earlier line of
that section and a later one differ, the later one holds, and sections 1 to 12 hold over both.

## Changed since 2026-12-27

Each line: the change, then the reason.

**The design**

1. Story S1 ("how a run that has rows reads the board") is no work any more: it is built as "safe resume" (commits
   `79980344` to `463a8a5a`). Section 3.1 states what is built and what the new stories rely on.
2. Decisions D5, D11 and D12 now describe built code, with its real names and rules: the audits after S1 changed
   them (`recorded_work(run, root)`, `RecordedWork.begun`, `unmarked`, `completed`, `planned_branches`,
   `before_finished`, `missed_marks`, seven rules in `built_work_problems`). The old text would mislead a card.
3. New fact the design relies on: `LeftOutService`, the check against git at Integrate (`365e4007`, `38a1412c`). It
   is the last guard of "no finished work lost silently" for a run that planned again. Section 6.3 walks its cases.
4. Roadmap 9.1 is on `dev`. The old section 11 ("to be read again when 9.1 has landed") is replaced by section 3.2,
   read in the tree: every path it named exists as named.
5. Pending work now lists every story in play, also one with no card left to do. Reason: a story canceled when all
   its remaining cards were in hand or built was no drift, so the run integrated it, while the same edit with one
   more open card left it out. Both now plan again and leave it out, as a resume does.
6. The watch is given the cards the plan reads finished and the board does not (`missed_marks`), and never compares
   them. Reason: since `03dccef5` the recorded stage of a resume writes those marks before any lane starts, so the
   old watch would plan again, for nothing, at the first card of every resume that repaired a mark. The "one plan to
   the same plan" exception of the old section 4 is gone.
7. A new round is prepared by the engine's own `_board_caught_up` (missed marks, then reopened stories), not by
   `reopen_stories` alone. Reason: a replan must leave the board as a resume leaves it (D3), and the resume now
   repairs marks first.
8. The sentence "no `done` row is ever rewritten" was false and is gone: a built card a person set back to `todo`
   is planned again and its row is written `pending`, by a resume today and by a replan. `has_finished` reads the
   phases for that reason.
9. A built card set back to `todo` while the run is live is said as it is (section 9): while its story's lane
   runs, the lane-end mark repair writes `done` again; after that the reset alone is no drift, and only a replan
   for another reason acts on it. The README's "left as you set it" holds for a paused run. The old text said
   "built again the next time the run plans" and did not say when that is.
10. The story rows at a run's end are decided from the stored run, not from the outcomes. Reason: a lane that
    yielded and a lane a pause stopped give the same outcome; writing by outcome would add a row event to runs whose
    board never changed, and their tests pin the exact events.
11. A store refusal (`RecordsRefusedError`, a busy database) during a replan is a refused read. Reason: it would
    have ended a live run with no report.
12. The wait has a second limit: `BOARD_WAIT_LIMIT = 240` refused reads in one wait, whatever their texts. Reason:
    two refusals that alternate would start the count again for ever; "no run hangs" then held only by argument.
13. The wait ends on `stop.stop_requested()`, not only on a pause or cancel. Reason: an aborted stop must end it too.
14. The claim swap is specified for an adopted hold too. Reason: a detached run, and `unlit resume --detach`
    (`e996c3d9`), drive the engine under an adopted lease.
15. The comment on a card canceled while it was built gives one way to drop the work: revert it in a later card.
    Reason: the README says only that since `04e4f930`; "start a new run without it" does not drop it.
16. Sections 10 and 15 to 17 (prototype outputs and three reviews) are condensed into section 10. Reason: they
    record `df2f3caf`; the full text is in commit `a7a58816`.

**The plan** (old: the 49 cards of the proposal; new: 39 in `f61bf8b5`, whose card numbers lines 17 to 22 use; 46
now, line 31)

17. Dropped: the 11 cards of S1 (built).
18. Dropped from card 6.4: the test of a resume over an earlier run's cards (branch deleted, renamed, only on
    `origin`). It is built: `test_milestone_preflight_service.py` and `test_resume_after_an_edit.py`.
19. Added: card 6.5, whole runs that planned again and then meet the check before Integrate.
20. Rewritten: 3.1 (change 5), 3.3 and 4.3 (change 6), 4.5 (changes 12, 13), 4.6 (change 11), 4.11 (change 7), 4.13
    (change 10), 2.2 (change 14), 5.1 (change 15), 8.1 (the README section "Changing the board of a paused run"
    did not exist on 2026-12-27; it now carries most of what the new part must change).
21. Corrected in place: cards 3.3 and 3.4 add no helper to `wired.py` (`retitled`, `rechained`, `moved`, `deleted`
    exist); `blocked` is `rechained`; `a_board_prefix` is `a_prefix`; `reopened_stories` takes `(root, plan)`.
22. Not split: no card passes 270 lines by estimate.

**The review of `f61bf8b5`** (each finding verified in the code; all stand)

23. Major 1, a card planned a second time was invisible to the watch: a taken card stayed settled for ever, so a
    built card set back to `todo`, planned again and then canceled or moved was built all the same. Now a card the
    new plan will build is compared again until its lane picks it (section 4, cards 3.3 and 6.5). The set of every
    card ever taken stays, for the claims and the checkpoint filter.
24. Major 2, a busy store or a refused board around a replan still ended the run with no report: the refusal
    comment is queued through the store (`CommentOutboxService.enqueue` catches nothing), and the upkeep, the plan
    rows and the re-roll ran outside any refused read (`MarkRepairService._status` re-raises a `BoardError`;
    `reopen_stories` catches only `CardStatusError`). Now a comment the store refuses to queue does not end the run
    (line 34 says what becomes of it), and the steps that prepare a round run inside the read, so their refusals are
    waited for and the steps repeated (D4, cards 4.6 and
    4.12). Repeating is safe after the claims were swapped: every step and the swap itself are idempotent.
25. Major 3, D13 wrote `stopped` on a complete story of a resumed run (killed after its last `subtask_done` and
    before `recorder.done()`): `left_started` now reads the last plan, and a planned story with nothing remaining
    is `done` (D13, card 4.14).
26. Major 4, a fresh run accepted boards its first replan refused or widened. A fresh run's preflight makes none of
    the checks of a run that has rows (`milestone_preflight_service.py:216` to `228`), so a finished story whose
    links do not hold, and a `done` story with an open card, were only met at the first replan, after any unrelated
    edit. The maintaining session decided that an edit must not stop or widen a live run because of something that was on the
    board when the run started and that the edit did not touch. D14 is the rule; story S9 builds it.
27. Minor 5: the ends are looked at in the order cancel, escalated lane, pause, refused board (`LiveControl`
    applies pending requests once more when the work has returned). Minor 6: the default pause of the test wiring
    raises, so a defect fails a test and does not hang the suite. Minor 7: an open card at the wrong depth is
    pending work. Minor 8: "block a story that already started: not acted on" was false and is rewritten (section
    9, section 12). Minor 9: card 3.7 changes the `bases` of a resumed story on a merged base; it is a named
    exception of `R-SAME`. Minor 10: the comment of a card canceled in hand says to leave its `blocked_by` edges.
    Minor 11: the report's `levels` after several rounds are defined (`carried_levels`) and pinned by a test.
28. Suspected, and true: a merged base built from a story canceled later still holds its work; the comment on the
    card no longer says the work is not integrated, only that the story's tip is not merged. Suspected, and true:
    the "edited while built" comment had one key per run and card, so a second build edited again got none; the
    key now holds a digest of the text the card has. Suspected, and taken: the whole-run test cards are split, so
    that no card of S6 holds more than four whole runs.
29. Settled by the coordinator: a board comment does not move a card's `updated_at`. The open question is gone.
30. The six open questions are decided as assumed (section 11).
31. The plan is now 46 cards: story S9 is new (2 cards), S4 has one more card (4.12), S6 has nine in place of
    five.

**The re-check of `23686ddf`** (eight points, each verified in the code; seven stand as written, one is solved
another way)

32. N1: `closed_again` closed every story that is `done` now and gained no card, also one that was open when the
    run started (a story the re-roll closed, or one a person set `done`, with a card open again). It now closes a
    story only when the first tree showed it `done` too (D14).
33. N2: a refused board lock while a round is prepared still ended the run: `set_card_status` lets `workflow`'s own
    `BoardLockError` through (`unlit/modules/workflow/application/controller.py:375`), a `RuntimeError` that `runs`
    may not import. The preparation now runs under `RunsBoard.write_lock`, which raises the `BoardLockError` of
    `runs`, a refused read. The lock is re-entrant for the thread that holds it
    (`unlit/modules/harness/adapters/process_lock.py:45`), so the writes inside take it again without waiting.
34. N3: a refusal met while the store is busy was lost: `record_notice` drops a store refusal without a word, and
    "told once" then kept it from being told later. A refusal now counts as told only when its comment was queued.
35. N4: with `asyncio.to_thread` a cancellation returns while the thread still writes, and the lease is then
    released under it. The swap, the preparation, the notices and the comment are now awaited to their end. Solved
    another way than asked: the engine hands its own waiter to the replan service as an argument; no shared public
    helper is made, because no part of the profile takes one (`kernel/` is `uses.never: pure`,
    `architecture/unlit/unlit.yaml:176` to `190`; a service file holds a class).
36. N5: a story has gained an open card also when that card is one this run began (a built card planned again has
    its row `pending` and is then a key of `begun`, not of `branches`).
37. N6: the warnings of a preparation are kept as each step gives them, so a repeated preparation loses none; a
    known fault is recorded and reported once per run. The engine does both.
38. N7: "no new card is stacked on a broken link without a refusal" held inside a story only. The sentence is
    corrected (D14); the rule is kept.
39. N8: card 4.13 needs 4.12; cards 4.5 and 4.6 show `accepted`; the test of a card planned twice blocks A by B.
40. Both files were then read from the top and made to agree: one set of signatures (section 6.2), one numbering
    of cards, the dependencies and the counts.

## 1. What it delivers

The owner's four behaviours, for the cards inside a milestone that is already running:

1. **You add, cancel or reorder cards that have not started:** the run finishes the cards in hand, then plans the
   rest again from the board. It is the same run: one run id, one lease, no stop and no restart.
2. **You edit a card that has not started:** the run builds it from the new text.
3. **You edit the card being built:** it is not interrupted. When it ends it gets a comment that it needs review.
4. **You cancel the card being built:** it is not interrupted and its work stays in the stack. A comment on the
   card says how to drop it.

Three bars hold for every other edit: **no finished work is lost without a word, no run hangs, no card is built
twice.** Where an edit is rare and supporting it would cost machinery, the run refuses it with a text that names the
card.

### What the summary does not say (read this first)

- **A board the run cannot plan holds the run, then escalates it.** No new card starts, the cards in hand finish, a
  comment on the milestone card says what is wrong, and the run reads the board again every 60 s. When the board is
  good again the run goes on by itself. After 30 reads with the same refusal (30 minutes) it ends `escalated`, and
  `unlit resume <run>` continues it once the board is fixed. `unlit resume` refuses the same board with the same
  text. "Refused" below means this.
- **Everyday cases of it:** you cancel the middle card of a chain and have not yet blocked the next card by the one
  before; you add a card and have not yet chained it; you put a new card in front of the card being built.
- **Refused, by rules that are built** (README, "Changing the board of a paused run"): an open card before a built,
  started or finished card; built cards swapped; a built card moved to another story or milestone; a card marked
  `done` whose branch does not exist or does not hold the card before it. To skip a card, cancel it.
- **Refused for as long as it lasts:** a card another live run holds, and a story blocked by an open card outside
  the milestone. The whole run waits, not only that story.
- **A replan moves the run's claims** in one step under its lease. So a second run on a card this run took in a
  replan is refused, and a card that left the plan is free.
- **Behaviour 4 is about a card.** When you cancel a whole story, the card in hand ends as planned, no other card of
  the story starts, and the run does not merge that story's tip. The report then carries the warning `the work of
  card X is left out: its story S is canceled, ...`, which is built. Work another story already stands on stays in
  that story's stack.
- **A built card set back to `todo` is not reliably built again by a live run.** While its story's lane runs, the
  run writes `done` again when the lane ends (warning `mark_repaired`), as today. After that lane has ended the
  reset alone starts nothing; when the run plans again for another reason, the card is planned as a resume plans
  it: built again when no built or started card stands after it, else refused. To be sure: `unlit pause`, set it,
  `unlit resume`.
- **Every milestone run gets the feature:** `unlit run --milestone`, each milestone of `unlit run --board`, a
  detached run, and `unlit resume` of a milestone run, attached or with `--detach`. `unlit run --story` and
  `unlit run --card` plan once, as today.
- **A fresh run is not stopped or widened by what was on the board when it started.** A story whose cards were
  the same at the run's start is judged as the start judged it: a finished card of an earlier run whose link does
  not hold is a warning, not a refusal, and a `done` story with an open card stays closed. Once an edit touches a
  story (a card added, removed, moved, reordered, or a card the run did not build finished or reset), that story is
  judged by the full rules. A run that is killed and resumed is judged by the full rules everywhere, as `unlit
  resume` does today.
- **After an escalation the other stories do not replan.** They finish on the plan they have and stop only before a
  card that is now canceled or finished. The `unlit resume` that follows plans from the board.

No command, option, exit code, event kind or run status is added. **No stored field, table or schema changes**
(section 8.3).

## 2. Requirements

"Built" means the safe resume holds it today; the new stories rely on it and add no code for it.

| Id | Requirement | State |
|---|---|---|
| `R-ADD` | A subtask, or a story with its subtasks, added to a running milestone is run by the same run once the cards in hand have ended. A card added and already finished is planned too, as a link. | new |
| `R-CANCEL` | A subtask or story that is `canceled` or `archived` before it starts is never driven. | new |
| `R-ORDER` | Cards and stories that have not started run in the order and on the stack the board gives at the replan. | new |
| `R-TEXT` | A card that has not started is built from the text the board shows when it starts. A text edit alone asks for no replan. | true today; pinned by a test |
| `R-INHAND` | A card in hand is never stopped, paused or restarted because the board changed. | new |
| `R-EDITED` | A card whose title or description changed while it was built ends `done` and gets one review comment and one `warning` notice naming the fields. | new |
| `R-ONCE` | A card this run built is not built again because the board missed its `done` mark. | built |
| `R-KEPT` | A card canceled or archived while it was built stays `canceled`, stays a link of its story's stack in every later plan, and gets one comment naming its branch and how to drop the work. | the plan rule is built; the comment is new |
| `R-BRANCH` | The branch of a card this run built or began is the branch its row records. | built |
| `R-REOPEN` | A card added under a `done` story is run; the story is opened on the board when the plan is accepted. | built for a resume; a replan calls the same code |
| `R-BUILT` | A plan that would lose built or begun work is refused, by a replan and by `unlit resume` alike, with one text. | built |
| `R-LINK` | A finished card this run did not build must be a real link, or the plan is refused. | built |
| `R-LEFT` | A run never ends `done` while a card it finished and that is in play is in no merged tip. | built (`LeftOutService`); tests after replans are new |
| `R-CLAIMS` | When a replan is accepted the run's claims become those of the new plan and of the cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and the run. | new |
| `R-WAIT` | While the board cannot be planned no new card starts; the reason is recorded and commented once per distinct refusal; the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with the same refusal, or `BOARD_WAIT_LIMIT` refused reads in all, the run ends `escalated` and can be resumed. | new |
| `R-CONTROL` | The lease, the heartbeat and the control window are never interrupted by a replan. A pause, a cancel or an escalation wins over a replan. The run row stays `started` from start to end. | new |
| `R-ESCALATED` | Once a lane has escalated, no lane yields for drift; a lane stops only before a card now out of play or finished. | new |
| `R-REPORT` | A run that planned again reports every completed card once; its total counts them; a refused end reports them; when it ends, no row of a story of the board is left `started`. | new |
| `R-SCOPE` | Every milestone run has the feature; a story run and a card run plan once. | new |
| `R-SAME` | No event kind, run status, command, exit code or stored field changes. A run whose board did not change writes the rows and events it writes today, with two exceptions: a resumed story on a merged base whose first card is finished builds no base, so the report's `bases` no longer lists it; a story a kill left `started` though every card of it was built is written `done` at the end of the resume. | new |
| `R-KNOWN` | A replan of a run that started fresh in this process judges a story by the full rules only when an edit touched it; what the first plan accepted about the other stories is a warning, and a story that was `done` at the start is opened again only when it gained or reset an open card. A plan that would lose this run's own work is always refused. | new |
| `R-DOCS` | The README says what a running milestone takes from its board; the decision is an ADR. | new |

## 3. What is there today (read at `35b0a131`)

Paths are under `unlit/modules/runs/` unless they start with `unlit/` or `tests/`. `L` = `application/logic`, `S` =
`application/services`.

### 3.1 Built: the safe resume, which the replan calls

`MilestonePreflightService.preflight(None, root=..., resume_run_id=<run>, ...)` plans a milestone run that has rows.
For a run with no story id it does, in this order (`_plan`):

1. `recorded_work(run, tree)` (`L/recorded_work.py`): `branches` (rows `done`), `begun` (other rows the run worked
   on), `kept` (built cards that stay links when out of play, unless the run stacked work around them), `stories`,
   `unmarked` (built cards the board shows not started because both marks were missed: the card was last written,
   `CardNode.written_at`, before the row's last phase started), `completed`.
2. `built_tree(tree, recorded)` (`L/built_tree.py`): a kept card out of play reads `done`; a built card shown
   `in_progress`, and an unmarked one, reads `done`; a `done` story with an open subtask reads `in_progress`.
3. `flatten_milestone(planned, planned_branches(planned, recorded))`: built and begun cards keep their row's branch.
4. `assert_card_shape`, `assert_no_open_outside_blockers`.
5. `built_work_problems(plan, run, elsewhere)` (`L/built_work.py`, seven rules): `CardShapeError("built work: ...")`.
6. `StoryCensusService.unlinked(root, links_to_check(plan, recorded), ...)`, then `before_finished(plan)`:
   `CardShapeError("stack: ...")`. Read-only git; a `WorkflowStepError` propagates.
7. `story_tips`, `milestone_claims`; then `RunRecords.live_claim(keys, excluding=<run>)`: `ClaimedError`.

It writes nothing, refreshes no git, and reads the clock only for a `ClaimedError`. It never asks whether the run's
lease is live: that refusal (`RunIsLiveError`) is the hold's, in `MilestoneEngineService.recorded`. Its
`milestone_card` is the tree as the board gave it.

`MilestoneEngineService.recorded`, on a resume of a milestone run, under the hold: the run row; then
`_board_caught_up(pre)`: `MarkRepairService.repair` for each card of `missed_marks(pre.milestone_card, pre.plan)`,
then `RepositoryUpkeepService.reopen_stories(reopened_stories(pre.milestone_card, pre.plan), pre.root)`; then
`record_plan`; then `reopen_rows`.

`IntegrationService.integrate`, with every tip merged, asks `LeftOutService.judge`: one `git for-each-ref
--no-merged` lists the local branches the integration branch does not hold; a row that `has_finished` and whose
branch is listed is `missing` when its card is in play (the run ends `escalated`, phase `integrate`), a `warning`
when the card or its story is out of play or gone. `bootstrap/` gives every milestone run that check.

A **fresh** run makes none of steps 1 to 3, 5 and 6 (`_built` answers the tree as it is and no recorded work;
lines 216 to 228 of the service): it plans a `done` story as closed whatever cards it holds, and looks up no
finished card. That difference is what D14 is about.

What the new stories rely on, and must not change for any call without `accepted` (D14): the seven steps above
and their texts; `_board_caught_up`;
`LeftOutService`; the README section "Changing the board of a paused run", which states the promises.

### 3.2 Facts the design uses

| Fact | Where |
|---|---|
| The lane reads the card and its story from the board right before it starts the card. | `LaneService._run_subtask` |
| The walk gets the card text once, at its start. | `SubtaskDriveService.drive` |
| A status only a person sets (`merged`, `canceled`, `archived`) is never overwritten by a mark or a rollup. | `L/missing_marks.py`; `unlit/modules/workflow/application/services/rollup.py` |
| A stopped lane keeps only its dependents from starting; every other lane goes on. | `SuperviseService`, `collect_outcomes` |
| `record_plan` writes the story row and the rows of the remaining subtasks, `pending`; phases stay. | `PlanRecordService` |
| A write of the run goes into the newest open hold of the calling context; a worker thread started with the context copied keeps it. | `DbRunHolds`, `RunHolds` docstring |
| A hold's claims are released by token when it exits; a claim counts only while its run's lease carries its token and is live. | `Lease.__exit__`, `DbLeases.claim_conflicts` |
| Pause and cancel reach the run through one window around the awaited work. | `RunRecords.controlled_async`, `LiveControl.controlled` |
| The milestone's claims: its card, every story of the plan, every remaining subtask, the integrate branch. | `L/claim_keys.py` `milestone_claims` |
| Start-ups of milestones in one loop take turns. | `MilestoneRunService._starting` |
| `LiveBoardService` and `BoardPreflightService.reread` never judge a started milestone. | their docstrings |
| The translators of `runs` are in `adapters/`; `runstore` owns its records; ADR 0001 is accepted. | `adapters/runstore_run_records.py`, `docs/project/adrs/0001-...` |

### 3.3 What is missing today

- A run plans once. `README`: "A milestone run plans once, when it starts or is resumed. It does not notice a board
  edit by itself."
- `RunRecords.hold` takes its keys when it is entered; nothing can change them.
- A lane builds its story's merged base each time it runs, also when the story's first card is finished
  (`LaneService.run`: `if root_plan.kind == "merged": self._build_base(...)`).
- A card edited or canceled while it is built gets no word.

## 4. The model

- **In hand:** a subtask from the moment its lane starts it until its walk returns; a merged base while it is
  built; Integrate from its start to its end. Nothing in hand is interrupted.
- **Taken:** the subtasks this process has started, ever. It is what the claims and the checkpoint filter read.
- **Settled:** the taken cards that the plan in force will not build again; the cards that plan reads finished and
  the board does not (the run itself writes their marks); and the cards finished in both boards compared. A
  settled card is never compared. A taken card the new plan holds as remaining (a built card set back to `todo`)
  is not settled until its lane picks it again.
- **Pending work** of a board: for each story in play, in order, its id, its `blocked_by`, and the ids of its
  subtasks that are not settled, each with whether it is finished; and the ids of the open cards below a subtask
  (cards at the wrong depth, which no plan holds). A story with no such subtask is still listed. Titles,
  descriptions and the statuses of stories and of the milestone are not part of it.
- **Drift:** the pending work of the board differs from that of the board as it was read for the plan in force.
- **A pick:** the moment the run compares the two: a lane, right before it starts a subtask or builds a merged
  base; the engine, after every lane has returned and before Integrate.
- **A replan:** the run plans its remaining cards again from the board, under the lease it holds, and runs its
  lanes again. A run may replan any number of times.

**Why the run cannot mistake its own writes for a person's.** The run writes a status on a card it took, on that
card's ancestors by rollup, on a card whose mark it repairs, and `in_progress` on a story it opens again. A card the
run is building or has built is settled; one it will build again is `todo` on both boards until it is picked. A
repaired mark is either on a card the plan reads finished (settled) or moves a card between
`todo` and `in_progress` (not compared). Story and milestone statuses are not compared. The run never changes an
id, an edge, a parent or whether a card is in play. So no write of the run is drift.

## 5. Decisions

### D1. The run plans again inside itself; it is not stopped and resumed

The engine's lane stage becomes a loop. When a pick finds drift, lanes stop starting cards; when every lane has
returned, the engine asks the resume preflight for this very run, moves the claims, records the new plan rows under
the lease it holds, and supervises the lanes again. Then Integrate, once.

Rejected: the run ends `stopped` and the board loop resumes it (the lease is released and taken again: another
process can take the run in the gap, an adopter sees the run end, a pause sent in the gap is lost, and a plain
`unlit run --milestone` gets nothing). Rejected: replan only when every lane has finished (an insert or a reorder
is not honoured).

### D2. Drift is a difference in pending work, not a fingerprint of the tree

Section 4. Text is not compared, because the lane reads the text when it starts a card. Rejected: a fingerprint of
every card with a list of exceptions for the run's own writes; each exception missed is a replan loop.

### D3. One plan function for a replan and for `unlit resume`

The replan calls `MilestonePreflightService.preflight(None, root=pre.root, resume_run_id=pre.run_id, ...)` on a
worker thread. So a board the replan refuses is a board `unlit resume` refuses, with the same text, and a plan the
replan makes is the plan a resume makes. A rule for a run that has rows goes into that preflight, never into the
replan alone. This design adds one argument to it, `accepted` (D14), and no rule.

For a run that started fresh in this process the replan gives `accepted`, and then the two differ on purpose: the
replan refuses less than `unlit resume` would (never more), and opens fewer stories again.

What the live run takes from the answer: `milestone_card`, `plan`, `levels`, `tips`, `keys`. Everything else stays
the first preflight's: `resumed` (so a fresh run never reports itself resumed), `run_record`, `max_concurrent`.

### D4. A board that cannot be planned is waited for, then escalated; one rule for every refusal

`BLOCKER_POLL_SECONDS` (60 s) between reads; `BOARD_WAIT_POLLS = 30` reads with the same refusal; the count starts
again when the refusal changes, because a changed refusal means somebody is at work on the board;
`BOARD_WAIT_LIMIT = 240` refused reads in one wait whatever their texts. Two refusals are the same when
`refusal_text` gives the same text: `<error type name>: <message>`, and for a `ClaimedError` the message without
the holder's pid, host and heartbeat age, which change between two reads.

A refused read is one that raises `BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`,
`StoryBlockedError`, `ClaimedError`, `NotResumableError` (the milestone left the board), `WorkflowStepError` (a git
error of the link lookups), `RecordsRefusedError` (the store is busy) or `BoardLockError` of `runs` (the board's
write lock was not taken). Any other exception propagates.

The read covers the steps that prepare the next round (the marks, the stories opened again, the plan rows, the
re-roll): one of these errors raised there is a refused read too, and the next read plans, swaps and prepares
again. Every one of those steps writes what it would write a second time, so repeating them is safe.

Rejected: go on with the old plan (a canceled card would be built); end the run at once (adding a card and chaining
it are two commands); wait without limit.

### D5. How a run that has rows reads the board: built

Section 3.1, steps 1 to 3. Nothing to build.

### D6. Every milestone run has it; nothing is opt-in at the command line

`bootstrap/` gives the engine the replan service. In code it is opt-in by wiring: `MilestoneEngineService(...,
replans=None)`, `SuperviseService.supervise(..., watch=None)` and `LaneService.run(..., watch=None)` behave as
today without it. Cost: one more read of the milestone's tree before each card starts.

### D7. The card in hand is judged when it ends, by its own lane

After a `done` drive the lane reads the card and its story once more and compares them with what it read before
the drive. No watch and no shared state. A story run does the same.

### D8. A replan moves the claims, in one step, under the lease it holds

`runstore` gains one use case, `SwapClaims(token, claims)`: in one write transaction, fenced by the hold's lease,
the claims of the hold become exactly `claims`; when another run's live lease holds one of them, nothing changes
and the answer is `ClaimHeld` with the holder. `runs` reaches it as `RunRecords.reclaim(token, claims)`. The replan
calls it with the new plan's keys and `card:<id>` of every taken card (a finished card keeps its claim).

The hold is named by its token, not by the calling context: in a board run several holds are open in one process.
It works for an adopted hold too (a detached run).

Rejected: leave added cards unclaimed (two runs could build one card); release the hold and take a new one (the
token would change under the poster, the control window and the heartbeat).

### D9. A card another run holds is a refusal like any other; nothing is parked

The whole run starts nothing, the comment names the card and the holder, and after 30 reads the run ends
`escalated`. Rejected: going on with the other stories (parking), which needed the run to know whether the holder
waits on it.

### D10. After an escalation, healthy stories finish on the plan they have

When a lane escalates, the watch stops asking, also when it already asks. From then a pick answers yes, except
before a card that is now out of play or finished.

### D11, D12. Built work stays where it was built; a finished card must be a real link: built

Section 3.1, steps 5 and 6. Nothing to build.

### D13. The rows of a run's end are read from the store

At every end of a run that has `replans`, the engine loads the run and writes each row of a story of the board that
the store still shows `started`: `done` when its carried outcome is `done`, or when it has no outcome and the last
plan holds the story with nothing remaining (a kill left the row behind after the story's last card); else
`stopped`. The rows `integrate` and `bases` are not stories of the board and are left as they are (`bases` stays
`started` today). A run whose board did not change, and that no kill interrupted, leaves no story of the board
`started`, so it writes nothing more than today; the row a kill left behind is the second exception of `R-SAME`.

### D14. A replan of a fresh run judges by the full rules only the stories an edit touched

Decision (the maintaining session's: an edit must not stop or widen a live run because of something that was already on the
board when the run started and that the edit did not touch). The run keeps, in memory, the milestone's tree as its
first preflight read it, when that preflight was a fresh one. Every replan hands it to the preflight as `accepted`.
With it:

- **A story is touched** when the first tree does not hold it, or when its in-play subtasks differ from the first
  tree's: their ids, their order in the chain, or, for a card this run neither built nor began, whether it is
  finished.
- **The links of a touched story are judged as a resume judges them:** its finished cards the run did not build
  are looked up (`stack:`), and an open card before a finished one is refused.
- **The links of an untouched story are judged as the start judged them:** what the lookup and `before_finished`
  say of it are warnings (`MilestonePreflight.warnings`, recorded as `board_fault_known` and put in the report),
  never a refusal.
- **Opening a `done` story again** does not depend on "touched". A story that is `done` now **and was `done` in
  the first tree** stays closed, unless it **gained an open card**: an open in-play subtask that was not open in
  the first tree, or that this run built or began (a built card set back to `todo`; planned again, its row reads
  `pending` and it is a card the run began). A story that was open in the first tree, or was not in it, is never
  closed by this rule: when it is `done` now and holds an open card, it is opened again, as a resume opens it.
- **Always, touched or not:** the shape check, the outside blockers, `built_work_problems` (this run's own work),
  the kept cards, the recorded branches, the missed marks, the claims.

Why it is sound, against each bar:

- *What the edit broke is refused.* An edit of cards changes the ids, the order or the finished cards of the story
  it is in, so that story is touched and judged in full. A card moved between two stories touches both.
- *Inside a story, no new card is stacked on a broken link without a refusal.* A new card touches its story, and
  a touched story's links are all judged. Across stories the rule is the start's: a new story blocked by an
  untouched story whose last card is a broken link gets the warning, not a refusal. Its first card is then cut
  from that story's tip: when the branch is missing the card fails at its worktree and escalates, loudly; when the
  branch exists the card is built on it. A fresh run of the same board does the same.
- *This run's own work is never lost.* The checks about its rows are not relaxed. The check before Integrate is
  not relaxed: an open card the start accepted in front of a finished one is built, and when no tip holds it the
  run ends `escalated` at Integrate and names the merge, as it does today without any replan.
- *Nothing is accepted that the start did not accept.* For an untouched story the plan is what a fresh run of the
  same board plans: `built_tree` changes it only through cards this run built, and those rules stay.
- *Git is not the board.* A branch deleted during the run touches no story. A card that would stack on it fails at
  its worktree, as it does today in a run that never plans again.

A run resumed in this process gives no `accepted`: its first plan was the full judgment, so nothing on its board is
"accepted unjudged". **A kill and `unlit resume`** of a run that started fresh is that case: the resume judges every
story in full and can refuse, or open again, what the fresh run let pass. That is what `unlit resume` does today
and what the README's "Changing the board of a paused run" says; it is not changed.

Rejected: **documenting the difference** (the reviewer's proposal): decided against. **Carrying the
texts of the first judgment** as "known": a text names the card and its branch but not the card after it, so a new
card put behind a broken link would be let through. **A snapshot per card** (the card before, the card after):
the same information as "the story's cards are the same", in more code. **Storing the first tree in the run:** it
would add a stored field, and a resume has the full judgment anyway.

## 6. The design

### 6.1 Pure rules (`L`, each with its unit test)

- `L/pending_work.py`: `pending_work(census, settled)`; `drifted(before, after, settled) -> bool` over two
  censuses of boards (`settled` grows by the subtasks finished in both); `misplaced(root) -> tuple[str, ...]`, the
  ids of the open cards below a live subtask of a live story; `plan_changes(before, after, taken) ->
  {"added": [ids], "removed": [ids]}` over two censuses of **plans**: `added` are the remaining subtasks of
  `after` that `before` does not hold at all; `removed` the remaining subtasks of `before`, not taken, that are not
  remaining in `after`.
- `L/refusal_text.py`: `refusal_text(error) -> str` (D4).
- `L/carried_outcomes.py`: `carried_outcomes(earlier, latest, stories) -> list[LaneOutcome]`: each outcome of the
  last round with what its story completed and warned before put first, no card twice; a story only earlier rounds
  hold is kept when `done`, turned `done` when it had yielded and has nothing left or left the plan with completed
  cards, dropped when it was `pending` or left the plan with nothing completed.
- `L/carried_levels.py`: `carried_levels(earlier, latest) -> list[list[PlannedStory]]`: the report's `levels`
  after several rounds: every story any plan of the run held as pending, once, at the level and with the geometry
  its newest plan gave it; a story the last plan no longer holds as pending keeps its last entry. Levels are in
  rising order; within a level the stories of the newest plan come first, in its order.
- `L/run_total.py`: `run_total(stories, completed) -> int`: the distinct subtasks of the last plan and of
  `completed`.
- `L/left_started.py`: `left_started(run, outcomes, stories) -> list[tuple[str, str]]`: for each story row of `run`
  whose status is `started` (the rows `integrate` and `bases` left out), its id and the status to write (D13);
  `stories` are those of the last plan.
- `L/accepted_board.py` (D14): `judged_stories(accepted, now, recorded) -> JudgedStories(touched, gained)`, over
  the censuses of the first tree and of the tree now, two sets of story ids;
  `closed_again(planned, tree, accepted, gained) -> CardNode`: `planned` with each story that both `tree` and
  `accepted` show `done` and that is not in `gained` given its `done` status back.
- `L/replan_comments.py`: `compose_board_refused`. `L/in_hand_comments.py`: `changed_fields`,
  `compose_edited_while_running`, `compose_canceled_while_running`, `compose_story_canceled_while_running`.
- `L/comments.py`: `compose_run_end` reads an `escalated` payload whose `phase` is `replan` as "the board could not
  be planned" and gives `unlit resume <run>` (today every payload with `phase` and no `failed_phase` reads
  "integrate failed" and gives the relaunch command).

### 6.2 Services

**`S/milestone_preflight_service.py`** (changed, D14): `preflight(..., accepted: CardNode | None = None)`, read
only for a resumed run with no story id. With it: the tree that is planned is `closed_again(built_tree(tree,
recorded), tree, accepted, gained)`; the links of touched stories refuse as today; the links of the other stories,
and their `before_finished` texts, are the answer's `warnings`, each with the words `on the board since the run
started: `
before it. Without it the service does exactly what it does today. `MilestonePreflight` gains `warnings:
tuple[str, ...] = ()`.

**`S/plan_watch_service.py`** (new): `PlanWatchService(board, root, milestone, built=())`, one per run, safe from
several threads (one lock around its state and its read). `milestone` is the raw node the plan was made from;
`built` the ids the plan reads finished and the board does not.

- `pick(subtask_id | None) -> bool`. Once a pick answered `False` for drift, every pick answers `False`, the board
  not read, until `replanned`. Otherwise it reads `board.tree(milestone.id, repo_dir=root)` and asks
  `drifted(flatten(<held>), flatten(<read>), <settled>)`, `<settled>` being the taken cards less those the plan
  in force will build again, and `built`. Equal, and `misplaced` of the two trees equal: the subtask, when named,
  becomes taken and settled; `True`. Different, or a `CensusOrderError` of the flatten: `False`. A `BoardError`
  propagates, as the card read that follows would.
- `asked`; `taken`, every card ever taken; `replanned(milestone, built, remaining)`: the node and the built cards
  to compare with from now on, and the ids the new plan will build, which are compared again until picked;
  `settle()` (D10): from then `pick(subtask_id)` answers `False` only when that card is out of play, finished or
  gone from the tree, and is never sticky; `pick(None)` is `True`.

It compares the board with the board, never with the plan's census, so the rules of section 3.1 cannot read as
drift.

**`S/story_recorder_service.py`**: `yielded(subtask_id) -> LaneOutcome`: the `stopped` outcome before that subtask;
writes nothing.

**`S/lane_service.py`**, `run(..., watch=None)`:

- before each subtask: the stop check, then `watch.pick(subtask.id)`, then the card read. On `False`:
  `LaneStopped(recorder.yielded(subtask.id))`, the stop not triggered, nothing read, written or driven. The mark
  repair at the lane's end runs as for any `LaneStopped`;
- a merged base is built only when the first remaining subtask is the story's first subtask, with or without a
  watch; before it: the stop check, then `watch.pick(None)`. A base-only lane asks no watch;
- after a `done` drive is recorded (D7): the card and its story are read again. Changed fields: notice
  `card_edited_while_running` and the review comment. Card out of play: notice `card_canceled_while_running` and
  its comment. Story out of play: its comment. Each after the done comment. A `BoardError` of the re-read is one
  warning; the card stays `done`.

**`S/supervise_service.py`**, `supervise(..., watch=None)`: hands the watch to every lane; a lane that raises
`LaneEscalated` calls `watch.settle()` before the exception goes on. The wait for a slot is not touched.

**`S/replan_service.py`** (new): `ReplanService(preflight, board, records, pause, watches, clock)`. It holds no
state of any run: one instance serves every run of a board run. `watches` builds a `PlanWatchService`
(`bootstrap/` hands the class: a service may not build another service).

- `watch(pre)`: the watch over `pre.root`, `pre.milestone_card` and the ids of `missed_marks(pre.milestone_card,
  pre.plan)`.
- `async replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)` answers
  `pre` itself (nothing to plan), a new `MilestonePreflight` (D3), `PlanRefused(detail)` (a new frozen value in
  `domain/preflight.py`), or `None` (a stop was requested). `accepted` is D14's tree, `None` for a run that was
  resumed. `prepare` is the engine's: it makes the board and the rows ready for the plan it is given. `waited` is
  the engine's too: it runs a call on a worker thread, with the context copied, and awaits it to its end even
  when the awaiting task is cancelled (the engine's `_to_completion`); every **write** of the replan goes through
  it, so a cancellation never releases the lease under a write. The two reads (steps 2 and 3) use
  `asyncio.to_thread`. One read:
  1. `stop.stop_requested()`: `None`;
  2. when the watch does not ask: `watch.pick(None)`; `True` answers `pre`;
  3. the resume preflight, with `accepted`;
  4. `records.reclaim(poster.token, <the new keys, then card:<id> of each taken card>)`, through `waited`; a
     `ClaimHeldError` is raised as `ClaimedError`, the clock read once;
  5. `prepare(new)` inside `board.write_lock(pre.root)`, the lock taken and the call made in one `waited` call, so
     on one thread;
  6. the notice `board_replan` (with `plan_changes`), through `waited`; `watch.replanned(new.milestone_card, <its
     missed marks>, <its remaining subtasks>)`; the answer.
  A refused read (D4), from any of steps 2 to 5: the watch still asks, so the next read makes every step again. A
  refusal whose text is not yet told is told: the notice `board_change_refused` and the comment
  `compose_board_refused`, in one `waited` call. It counts as told when the comment was queued; a comment the store
  refuses to queue (`RecordsRefusedError`) leaves it untold, and the next read with that text tries both again (the
  notice may then be there twice; the comment is posted once, by its key). Then the limits; then `await
  pause(BLOCKER_POLL_SECONDS)`.

**`S/milestone_engine_service.py`**: `__init__(..., replans: ReplanService | None = None)`. For a run with
`replans` and no story id, the work given to `controlled_async` is a loop over the preflight and rows in force:

1. the supervisor plan. Its `checkpoints` are the recorded stage's less the taken cards and `base-<story>` of every
   base an outcome carries (`None` stays `None`), so a checkpoint is continued at most once;
2. supervise with the watch; fold with `carried_outcomes`;
3. a requested stop or an escalated outcome ends the loop;
4. `replans.replan(...)`: `pre` itself ends the loop (Integrate follows); `None` ends it; `PlanRefused` ends it; a
   new preflight: again from 1. The engine's `prepare` did, inside the read: `_board_caught_up(new)`,
   `record_plan`, `reroll_stale_stories`; the warnings of each step are kept as the step returns them, so a
   preparation that is repeated loses none; each text of `new.warnings` the run has not met before is recorded as
   one notice `board_fault_known` and kept once. The rows in force are the earlier rounds' rows with the new rows
   over them; the levels in force are `carried_levels`.

One supervisor, one poster, one stop and one control window serve every round. After the loop every end reads the
last preflight and rows; the report's `levels` are the carried ones, so a story finished in an earlier round is
still listed. The ends are looked at in this order: a cancel, an escalated lane, a pause, a refused board, then
Integrate. A cancel or a pause can arrive after the wait has given up, because the control window applies pending
requests once more when the work returns; it then wins. At every end: D13, and the run-end total is `run_total`.

**The `PlanRefused` end.** The run row is written `escalated`; no Integrate runs; the report is
`integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"), warnings)` with
`completed` added, then `resumed`, `took_over` and `bases` as every report. `milestone_status` reads it
`escalated`, as it reads every `escalated` payload; only `compose_run_end` reads `phase`.

**`runstore`** (D8): `DbLeases.replace_claims`, `DbRunStore.replace_claims` (fenced), `Lease.reclaim`,
`DbRunHolds.reclaim`, the port `RunHolds.reclaim`, `HoldService.reclaim`, the command `SwapClaims`, the result
`SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused`, the controller's `swap_claims`. **`runs`**:
`RunRecords.reclaim`, filled by `adapters/runstore_run_records.py`.

### 6.3 The hard cases

**The resume preflight inside a run that is live.**

| Part of a resume | In a replan |
|---|---|
| The live-lease check | Not in the preflight (section 3.1). `unlit resume <run>` typed meanwhile is refused by the hold, as for any live run. |
| The claims check | `live_claim(keys, excluding=<this run>)`: the run's own claims are no conflict. The swap then decides (6.4). |
| `resumable_run` | Refuses a canceled or `done` run. A live run's row is `started`. |
| The run's rows | Read when no lane runs. A card that was in hand has ended: `done`, or the loop ended first (escalated, stopped). So `begun` holds only rows an earlier life of the run left open, and rows of built cards an earlier round planned again (`pending`, with phases); both are judged as a resume judges them. |
| Row statuses after `record_plan` | A row a resume reopened as `started` is written `pending` again; its phases stay, so `has_begun` still holds. A row with no phase reads "not begun", which is true. |
| Checkpoints | Read once, at the recorded stage. A card added later has none and starts afresh. A card taken, and a base built, are filtered out (6.2, step 1). A card an earlier life began, that was out of the first plan and came back, starts afresh on the branch it has. |
| Orphan attempts, `reopen_rows`, the digest checks, git refresh | The recorded stage only. A replan does none. |
| Repairs of board marks and reopened stories | `_board_caught_up(new)` in every round, as the recorded stage does. The watch ignores those marks (section 4). |
| Pending comments of the start flush | Not flushed again: a new card has none. |
| What a fresh run's start let pass | Kept as the start judged it, for the stories no edit touched (D14). A resumed run's start was the full judgment. |
| `resumed` in the report | The first preflight's (D3). |

**`recorded_work` and `written_at` on cards the live run has just written.** `unmarked` asks: is the row `done`,
does the card read `todo` or `blocked`, and was the card last written before the row's last phase started? For a
card this process built: the walk wrote `in_progress` and `done`, both after a phase started, so the card reads
`done` and the question does not arise. When both marks were refused and the lane-end repair too, the card reads
`todo`, last written before the run touched it: unmarked, read `done`, and `_board_caught_up` writes the mark. One
gap, known and narrow: the board refuses every mark of a card **and** a person edits that card after its last
phase started. The edit moves `written_at`, so the card reads as a person's reset: it is refused (a built card
stands after it) or built again. Both marks and the repair must fail first.

**A card planned a second time.** A built card set back to `todo` after its story's lane ended, then a replan for
another reason: the card is remaining in the new plan and its row is written `pending`. It is taken, but not
settled (section 4), so canceling it, moving it or putting a card before it is drift again, and the run plans once
more before its lane starts it. When its lane picks it, it is settled again and in hand.

**A store or a board that refuses around a replan.** The refusal comment is queued through the store: when the
queue is refused the refusal stays untold and is told at a later read. The marks, the stories opened again, the
plan rows and the re-roll run inside the read (step 5), under the board's write lock as `runs` takes it: a
`BoardLockError`, a `BoardError`, a `RecordsRefusedError` or a `WorkflowStepError` there is a refused read. Without
that outer lock a refused lock would reach the engine as `workflow`'s own error, which `runs` cannot name. The
claims were already swapped to the new plan; the next read plans from the board again and swaps again, which
changes nothing when the plan is the same and moves the claims to the newer plan when it is not. Rows of a
plan that was then replaced are `pending` rows of cards not started, as after a kill in the middle of
`record_plan`. A run can no longer end with no report because the store was busy for a moment between two cards.

**The check before Integrate (`LeftOutService`) after replans.**

| Case | What happens | Why |
|---|---|---|
| A card canceled while in hand, with cards after it | Integrated; not named | The later cards stand on its branch; the tip holds it. |
| A card canceled while in hand, last of its story | Integrated; not named | Kept: it reads `done`, so it is the story's tip. Without a replan the plan in force already has it as the tip. |
| A card canceled while in hand that escalated | The run ends `escalated`; the resume drops the card; not named | Its row never finished (`has_finished` is false). |
| A story canceled, with cards this run built | Replan (change 5); the story is not planned; its tip is not merged; one warning per built card | `left_out`: "its story S is canceled". When another story stands on it, directly or through a merged base built before the cancel, git holds the work, the integration holds it, and nothing is named. |
| A built card deleted from the board | Left out with a warning when no built card stands on it | `left_out`: "it is no longer on the milestone". |
| A built card moved to another story or milestone | No drift (it is taken). At the next replan: refused (`built work:`). With no replan: integrated where it was built | The plan in force still holds it. |
| A built card set back to `todo` and built again in a later round | Its row is written `pending` and the card is driven again on its branch, as a resume does. Killed in the middle: the resume plans it again; at Integrate a finished card no tip holds escalates and names the merge | `has_finished` reads the `mark_done` phase, so the row counts though it reads `pending` (`8e704cd3`). |
| Several replans | Each plan comes from the board and the rows; the check reads the rows and git once, at the end | It does not depend on the number of plans. |

**The claim swap.**

- *Two live runs and one card.* The card moves from milestone A to B, both running, the card not started. B's
  replan is refused (`ClaimedError` from the preflight) and waits. A sees drift at its next pick, plans again
  without the card, and the swap frees it. B's next read takes it. When A took the card, A keeps the claim until it
  ends: B waits, ends `escalated` after 30 reads, and its resume refuses the card, whose branch under B's prefix
  does not exist (`stack:`), until a person cancels it or moves it back.
- *A claim lost between the read and the swap.* The swap finds it in its own transaction: nothing changes, the read
  is refused, the watch still asks.
- *A crash between the swap and the new rows.* The claims are those of the new plan, the rows those of the old. The
  lease goes stale, and a claim counts only under a live lease, so every claim of the run is dead. The resume plans
  from the board and takes its own. Rows half written are `pending` rows of remaining cards.
- *The lease fence.* The swap is fenced: a process whose lease was taken over gets `LeaseLostError` and changes no
  claim. A key the run holds under an older token of its own is no conflict and moves to the new token.
- *Two runs that each receive a card of the other.* A refused read swaps nothing, so both keep the card the other
  needs and both end `escalated`. The run that ends frees its cards.

**Lanes side by side, and merged bases.** A lane that yields is a `LaneStopped`: only its dependents do not start.
A lane with a card in hand finishes it and yields at its next pick. A lane that waits for a slot yields when it
gets one; in a board run another milestone may hold the slots, so the replan can be late by one of its stories.
Nothing is lost. A base-only lane builds its base in every round: the merge is skipped (`already_merged`), the
suite is verified again. That costs one suite per round for such a story and is left as it is. A story on a merged
base whose first card is finished does not build the base again (new, section 6.2).

**Pause, cancel, kill.**

- *While lanes drain:* as today. The lanes a pause stops write their story rows; the lanes that yielded are
  `stopped` outcomes "before" their next card, and their rows are written at the end (D13).
- *While the run waits for the board:* seen after the pause in flight, at most 60 s later. The run ends `stopped`
  or `canceled` with the usual report.
- *Between two rounds:* the next round's lanes see the stop before their first card.
- *A kill at any point:* the run row stays `started`, the lease goes stale, `unlit resume` plans from the board by
  the same rules. During the wait: the resume refuses the same board with the same text until it is fixed. After
  `_board_caught_up` and before the rows: the story is open on the board, which is what the next plan reads.
- *A cancellation of the run's task* (a board run torn down): the pause and the two reads let it through at once
  (their threads only read); every write of the replan is awaited to its end first (`waited`), so the hold is
  released only when no thread of the run still writes.

**A board run.** Each milestone run of `unlit run --board` plans again by itself, in the one event loop. The
replan's reads run on worker threads; its wait holds no slot and no thread. The board loop does not take part:
`LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService` and `BoardRunService` are not changed. A
milestone that ends `escalated` after the wait is an `escalated` entry, and its dependents are `blocked`, as for
any escalation. A card moved from a running milestone into one not started is a held claim at the re-read: the
receiver is set aside and judged again at every pick, as today, and joins once the sender has planned again. The
start-up lock (`MilestoneRunService._starting`) is not taken by a replan: it refreshes no git.

**A run started by an older build.** A replan reads and writes nothing an older build did not: story and subtask
rows, `warning` notices, `run_claims` rows, comments. A run started before this feature and resumed by the new
build gets it at once: the first plan is the resume's, and every later one is the same call. A run started by the
new build and resumed by an older one that has the safe resume plans from the board by the same rules. An older
build without the safe resume has the faults the safe resume fixed; nothing here adds to them.

**Replan loops that make no progress.** A round starts only when pending work differs from that of the node the
watch holds, and the watch takes the new node at every accepted replan. No write of the run is drift (section 4).
So a second round needs a second change by a person. Every wait is bounded twice (D4).

### 6.4 Claims

The run's claims are those of its plan and of the cards it took: the milestone card, every story it plans, every
remaining subtask, every subtask it started, the integrate branch. A replan makes them so again with one swap: keys
of cards that left are released, keys of cards that joined are taken, a key that stays keeps its row. A `--card` or
`--story` run on a card the run plans is refused with `ClaimedError`, also for a card taken in a replan.

## 7. Notices and comments

Notices are `warning` events with `code` and `text`; no new event kind.

| Code | Extra keys | When | Comment |
|---|---|---|---|
| `board_replan` | `added`, `removed` | the run planned again | none |
| `board_change_refused` | none | the first read at which this refusal could be told (D4, section 6.2) | milestone card: the refusal, that no new card starts, that the board is read every minute, and `unlit resume <run>` after 30 minutes |
| `board_fault_known` | none | a replan of a fresh run met a fault of a story no edit touched (D14); once per run for each text | none; the text is in the report's `warnings`, once |
| `card_edited_while_running` | `fields` | a card's text differs when its walk ends | the card: `unlit: review needed, this card was edited while it was built`, with the fields. Its key holds a digest of the card's text now, so a second build edited again gets its own comment |
| `card_canceled_while_running` | `status`, `branch` | a card is out of play when its walk ends | the card: it was finished; its work is kept on `<branch>` and stays in its story's stack; leave its `blocked_by` edges as they are; to drop the work, revert its commits in a later card |
| (none) | | a card's story is out of play when its walk ends | the card: no other card of the story starts and the run does not merge the story's tip; work another story already stands on stays in that story |

## 8. Contracts

### 8.1 That change

| Contract | Change |
|---|---|
| `MilestoneEngineService` | takes `replans`; `run` may supervise more than once; the `PlanRefused` end; story rows left `started` are written at a run's end; the total is `run_total` |
| `MilestonePreflightService.preflight` | takes `accepted` (D14); unchanged without it. `MilestonePreflight` gains `warnings`, empty by default |
| `LaneService.run` | takes `watch`; a merged base is built only before the story's first card, so a resumed story whose first card is finished builds none and the report's `bases` does not list it (today it is listed, with every tip `already_merged`); a `done` card is read again |
| `SuperviseService.supervise` | takes `watch` |
| `StoryRecorderService` | gains `yielded` |
| `compose_run_end` | reads `phase == "replan"` |
| `runstore` contract | one more command and result union; `RunHolds` and `RunRecords` gain `reclaim` |
| `tests/modules/runs/application/wired.py` | `Wired.engine` builds the engine with a `ReplanService`, as `bootstrap/` does |
| README | "A milestone run plans once ... does not notice a board edit by itself"; the bullet on a story added after the start; "A started milestone is never changed" |

### 8.2 That hold

| Contract | Why |
|---|---|
| The rules of section 3.1, for `unlit resume` and for every call without `accepted` | one card (9.2) names `milestone_preflight_service.py`, and adds an argument that is `None` by default; no card names `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py` or `integration_service.py` |
| Board runs | `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py` are in no card |
| Story and card runs | the engine builds no watch for a run with a story id; `CardRunService` has no lane. A story run gains only the judgment of D7 |
| The profile, the guards, the gates, existing tests | no card names `architecture/`, `tests/architecture/`, `ruff.toml` or `pyproject.toml`; no existing assertion is edited |
| The `am` recordings | not touched |

### 8.3 Stored data, and older builds

**Nothing stored changes.** No card names `runs/domain/models.py`, `runstore/domain/`, a migration, or the journal's
event kinds. The swap deletes and upserts `run_claims` rows of the shape that exists and writes no event. The new
notices are `warning` events with new `code` values; a reader that does not know a code shows its `text`. The
report of the refused end has the keys of an Integrate escalation and `completed`; its `phase` is `replan`, a new
value of an existing key that only the run-end comment reads. An older build reads all of it. If a card finds that
it needs a new field, table, column or event kind, it stops and says so: that is not approved here.

## 9. What the user sees, case by case

"The run" is any milestone run (section 1).

| You do | The run does |
|---|---|
| Add a subtask, chained after the last one | Cards in hand finish. Then the run plans again and builds the new card in its place. `unlit watch` shows one `board_replan` warning. |
| Add a subtask and forget to chain it | No new card starts. The milestone card gets a comment with the shape error. Chain it and the run goes on within a minute. After 30 minutes it ends `escalated`; fix the board and `unlit resume`. |
| Put a new card before the card being built, or before a built one | **Refused** when the card in hand has ended: `card X is open and stands before card Y, which this run already built`. Move it after the built cards. |
| Add a story with subtasks | As a new subtask; the story runs in the level its `blocked_by` gives. |
| Add a subtask under a story that is `done` | It is built. The story turns `in_progress` when the run plans, then `done` again. |
| Cancel a card that has not started, last of its chain | It is never built. |
| Cancel a card in the middle of a chain | The board is unsound until the next card is blocked by the one before. The run waits as above, then builds the next card on the card before. |
| Reorder cards that have not started | They are built in the new order, each stacked on the one before. |
| Edit the text of a card that has not started | Nothing happens now. The card is built from the new text. |
| Edit the text of the card being built | It goes on with the text it started with, ends `done`, and gets `review needed, this card was edited while it was built`. |
| Cancel the card being built | It goes on, its work stays in the stack and is integrated, the card stays `canceled`, and a comment names the branch and how to drop the work. Leave its `blocked_by` edges as they are. |
| Cancel the story of the card being built | That card ends as planned; no other card of the story starts; the story's tip is not merged; the card says so and the report warns `the work of card X is left out`. |
| Cancel a story whose cards are all built, before Integrate starts | The run plans again without it; its tip is not merged; the report warns for each built card. |
| Set a card that has not started `done` by hand | **Refused** unless its branch exists and holds the card before it. Cancel it to skip it. |
| Set a story `done` by hand, during the run, while it has open cards | Its cards are built all the same, and the story is opened again. Cancel the story to skip it. |
| Delete a built card | The run plans again without it: its work is left out with a warning, or stays when a built card stands on it (changed 2026-12-30: before, a live run integrated it without a word). |
| Move a built card to another milestone | **Refused**, as by `unlit resume`: the run waits, naming the card and the way out (changed 2026-12-30). |
| Swap two built cards, move a built card to another story | **Refused** at the next replan, by the built rules, and by `unlit resume` with the same text. If nothing else changes, the run does not plan again and integrates the card where it was built. |
| Set a card the run built back to `todo` | While its story's lane runs: the run writes `done` again when the lane ends (warning `mark_repaired`). After that lane ended: nothing by itself; at the next replan it is built again when no built or started card stands after it, else **refused**. To be sure it is built again: pause, set it, resume. |
| Block a story that already started by another story | The run plans again. The story's cards that have not started now wait for the new blocker: when the blocker is open they start after it has ended, and when it escalates they do not start. The stack is not moved: the story keeps the root it started on, its cards stack on its own cards, and no merged base is built for it. So its cards do not see the blocker's work; Integrate merges both stories. |
| Edit one story of a run that started fresh, while another story has an old fault (a finished card of an earlier run whose branch is gone, a `done` story with a forgotten open card) | The run plans again for your edit. The old fault is a warning (`board_fault_known`), the `done` story stays closed. A resume after a kill judges everything in full and can refuse it; the text says what to do. |
| Add a card to a `done` story that also holds a forgotten open card | The story is opened again and both cards are built: the story gained an open card. |
| Add an open card below a subtask (the wrong depth) | **Refused**: the run plans again and the shape check names the card. Move it under the story. |
| Move a card that has not started to another milestone that also runs | The run it left drops it at its next replan and frees it. The run that receives it is refused meanwhile and goes on when the card is free; after 30 minutes it ends `escalated`. |
| Start `unlit run --card` or `--story` on a card the run plans | Refused with `ClaimedError`, also for a card the run took in a replan. |
| Add a card while a `--card` run builds it | Refused while that run is live. When it has ended the card is `done`: taken as built only if its branch holds the card before it. |
| Cancel or archive a card an earlier run finished | The run plans again without it. When a card stands after it, re-chain that card, or the plan is refused. |
| Rename a finished card | Nothing; the cards after it keep stacking on its branch. |
| Change the board after one story escalated | The other stories finish what they planned and stop only before a card now canceled or finished. |
| Change anything after Integrate started | Not seen. The run ends; the next run takes it. |
| `unlit pause` or `unlit cancel` at any moment | As today. While the run waits for the board it takes up to a minute. |
| Run `unlit run --story` or `--card` and change the board | The run builds what it planned. A story run reads each card's text when it starts it, and flags a card edited or canceled while it was built. |

## 10. Evidence, and what it is worth now

The design of 2026-12-27 was built four times as a prototype on `df2f3caf` and its faults were reproduced by an
independent reviewer three times; commit `a7a58816` holds the outputs (its sections 10 and 15 to 17). What carries
over, and what does not:

| Claim of 2026-12-27 | Standing at `35b0a131` |
|---|---|
| The loop, the watch, the wait, the swap and the in-hand judgment work together over whole runs (20 scenario tests) | The shape is unchanged; the code under it moved. To be proved again by stories S4 to S7. |
| With the watch wired into every milestone run, every existing test passed (16 896) | Not known. The suite has changed, and the recorded stage now writes marks before the lanes; change 6 is there so that this is no drift. Card 4.15 stops if an existing test fails. |
| A merged base built only before a story's first card changes no existing test | Not known. Card 3.7 stops if one fails. |
| `xarch` refuses a service that builds `PlanWatchService` (`built_by`) | The rule is in the profile today; `bootstrap/` hands the class. |
| The preflight rules (kept, branch, reopened, built work, links) | Built, with their own tests, and changed by the audits. Not this design's to prove. |

Read, not run, for this revision: every claim of sections 3, 6.3 and 8.3.

**Not settled from the code:**

- how the guards `pass-through` and `no-duplicates` judge `HoldService.reclaim`, `DbRunHolds.reclaim` and the
  upsert shared by `take_lease` and `replace_claims`. Their siblings of the same shape pass today;
- the line estimates. The prototype's production code was small (about 500 lines for the whole); most of each
  estimate is tests and docstrings.

## 11. Decided by the maintaining session

The first corrected version asked six questions. Its answers were not put to the owner: the maintaining
session took each assumed answer as the decision, and decided
one more.

1. A run waits for a board it cannot plan for 30 reads one minute apart with the same refusal, and never more than
   240 refused reads (4 hours) in one wait; then it ends `escalated`.
2. A replan is shown as a `warning` event only, with no comment on the milestone card. A refusal is commented.
3. A built card set back to `todo` while the run is live is marked `done` again when its story's lane ends, and is
   otherwise acted on only at the next replan (section 9). The README says "pause first".
4. A canceled story's tip is not merged, with a warning, also when the story is canceled after all its cards are
   built.
5. The comment of behaviour 4 gives one way to drop the work: revert its commits in a later card.
6. A new card put in front of the card being built is refused until it is moved after it.
7. An edit does not stop or widen a live run because of something that was on the board when the run started and
   that the edit did not touch (D14).

Nothing is open. The owner can overrule any of these; only the four behaviours of section 1 are the owner's own.

## 12. Out of scope

Pausing or restarting a card in hand. Renaming the branch of a card that has not started. Moving built work.
Skipping a card or a story by setting it `done`. Moving the stack of a story that already started when it gets a
new blocker (the order is honoured, section 9). Going on with the other stories while a card is held by another run.
Building a merged base again when a blocker's tip
moved. Ending a slot wait for a replan. Ending the wait for the board at once on a pause. Planning again only
because a card this process built was set back to `todo`. A file or database watch. Live story and card runs. A
change after Integrate started. Dropping the work of a canceled card by the run itself. Canceling the milestone
card of a running run (use `unlit cancel`). Release, tag, version bump, reinstall.
