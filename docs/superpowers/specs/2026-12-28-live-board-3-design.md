# Live board, milestone 2: a running milestone follows its board

Date: 2026-12-27, revised three times the same day after three rounds of independent review (sections 15 to 17).
Status: proposed; the owner approved
building the feature on the four behaviours of section 1.
Plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`.

**This spec replaces section 8 ("Phase 2") and open questions 7 and 8 of
`docs/superpowers/specs/2026-12-26-live-board-design.md`** (branch `docs/live-board-spec`, commit `9561717c`). Sections 1
to 7 of that file are milestone 1, which is built (`dev`, release 0.3.0) and is not changed here. Section 12 lists what
changed against the old section 8, and why. **This revision also replaces the first version of this file** (commit
`5beafce3`): a reviewer rebuilt that design and reproduced faults in it; section 15 lists each finding and what
became of it. **The third version is also simpler than the second** (commit `69fbd0c0`): section 16 lists what was cut
and what the user then sees. **This fourth version** is the third (commit `e2a677e8`) with seven changes of rule from
the last review, and nothing else: section 17 lists them, what was proved for each and what was only read.

Written against `dev` at `df2f3caf`. Nobody could answer questions while it was written: section 13 lists each open
question with the answer this spec assumes. Every claim about today's code was read in the code. The claims marked
*tried* were run in a throwaway worktree of `df2f3caf` under `~/.cache/`, removed afterwards; section 10 gives the
real output.

**Roadmap 9.1 (bootstrap untangle) lands on `dev` before this is built.** Every path below is the path after 9.1.
Section 11 lists the files of 9.1 this milestone relies on, to be read again when 9.1 has landed.

## 1. What it delivers

The owner's four behaviours, for the cards inside a milestone that is already running:

1. **You add, cancel or reorder cards that have not started:** the run finishes the cards in hand, then plans the rest
   again from the board. It is the same run: one run id, one lease, no stop and no restart.
2. **You edit a card that has not started:** the run uses the new text when it gets there.
3. **You edit the card being built:** it is not interrupted. When it ends it gets a comment that it needs review,
   because it was changed midway.
4. **You cancel the card being built:** it is not interrupted and its work stays in the stack, because later cards
   build on it. A comment on the card tells how to drop it.

### Where the design goes beyond or stops short of the four (read this first)

None of the four is departed from. The design holds to three bars: **no finished work is lost without a word, no run
hangs, no card is built twice.** Where an edit is rare and supporting it would cost machinery, the run refuses it with
a text that names the card, and nothing more. What the summary does not say, and the owner should know:

- **A board the run cannot plan holds the run, then escalates it.** No new card starts, the cards in hand finish, a
  comment on the milestone card says what is wrong, and the run reads the board again every 60 s. When the board is
  good again the run goes on by itself. After 30 reads with the same refusal (30 minutes) it ends `escalated`, and
  `unlit resume <run>` continues it once the board is fixed. `unlit resume` refuses the same board for the same reason.
  Everything below that says "refused" means this.
- **Everyday cases of it:** you cancel the middle card of a chain and have not yet blocked the next card by the one
  before; you add a card and have not yet chained it.
- **Refused: moving work that is built.** A card put in front of a card this run built; two built cards swapped; a
  built card moved to another story or to another milestone; a built card set back to `todo` when a card after it is
  built too (its new work would be missing from the stack).
- **Refused: a card marked `done` that is no real link of the stack.** This is a card this run did not build: set
  `done` by hand, or built by another run somewhere else. The run checks that its branch exists and holds the branch
  of the card before it. If the branch is missing, the text says to cancel the card; if it does not hold the card
  before, the text says which branch to merge into which. So to skip a card, **cancel it**; do not set it `done`.
  Cards an earlier run finished pass as they do today but for two cases named in D12, also when their branches are
  only on `origin`, or when an
  older branch of the chain was deleted or its card renamed; a story whose work is landed and whose branches are
  gone is left to Integrate, as today.
- **Refused for as long as it lasts: a card another live run holds**, and a story blocked by an open card outside the
  milestone. The text names the card and the run that holds it. The whole run waits (it is not only that story), and
  ends `escalated` after 30 minutes like any other refusal. A card moved between two milestones that both run clears
  by itself when the milestone it left plans again, which is at its next card.
- **A replan moves the run's claims.** When the run plans again it releases the claims of the cards that left its
  plan and takes the claims of the cards that joined, in one step under the lease it holds. So a second run on a card
  this run plans is refused.
- **Setting a story `done` by hand does not skip its cards.** A `done` story that holds an open card is opened again
  when the run plans. To skip a story, cancel it.
- **Behaviour 4 is about a card.** When you cancel a whole *story* while one of its cards is built, that card ends as
  planned, no other card of the story starts, and the story's branches are kept but **not integrated**. The card gets
  a comment that says so.
- **Every milestone run gets the feature, not only `unlit run --board`.** `unlit run --milestone`, each milestone of
  `unlit run --board`, a detached run and `unlit resume` of a milestone run all behave as above. `unlit run --story`
  and `unlit run --card` do not: they run what they planned (section 9).
- **After an escalation the other stories do not replan.** Once one story of the run has escalated, the stories that
  are still healthy finish on the plan they have, and only stop before a card that is now canceled or `done`. The
  `unlit resume` that follows plans from the board.

No command, option, exit code, event kind or run status is added, and no stored field of a run changes. A run recorded
before this feature reads and resumes (section 8).

## 2. Requirements

Each id is named by at least one task of the plan.

| Id | Requirement |
|---|---|
| `R-ADD` | A subtask, or a story with its subtasks, added to a running milestone is run by the same run once the cards in hand have ended. A card added and already finished when the run next looks is planned too: it is a link (`R-LINK`) and is integrated. |
| `R-CANCEL` | A subtask or a story that is `canceled` or `archived` before it starts is never driven. |
| `R-ORDER` | Subtasks and stories that have not started run in the order and on the stack the board gives when the run plans again. |
| `R-TEXT` | A card that has not started is built from the title and description the board shows when it starts. A text edit alone asks for no replan. |
| `R-INHAND` | A card in hand is never stopped, paused or restarted because the board changed. |
| `R-EDITED` | A card whose title or description changed while it was built ends `done` and gets one review comment and one `warning` notice naming the fields. |
| `R-ONCE` | A card this run built is not built again because the board missed its `done` mark. |
| `R-KEPT` | A card canceled or archived while it was built stays `canceled` on the board, stays a link of its story's stack in every later plan of the run, and gets one comment naming its branch and how to drop the work. |
| `R-BRANCH` | In a plan of a run that already built cards, the branch of a built card is the branch its row records, whatever the card's title is now. |
| `R-REOPEN` | A card added under a `done` story is run, whoever closed the story and whenever: the story is opened on the board when the plan that holds the card is accepted. |
| `R-BUILT` | A plan in which a card this run built is under another story or another milestone, or (the first card of a story excepted) follows another card than the one its recorded base names, or stands after an open card of its story, is refused, by a replan and by `unlit resume` alike. A resume of a run recorded before this feature is not refused for the cards that run built around a canceled one. |
| `R-LINK` | Every finished card this run did not build is looked up. Its branch must hold the branch of the nearest card before it whose branch exists. A missing branch is refused when an unbuilt card would stack on it, or when it is the last card of a story this run has a row for; else it is left to Integrate. The refusal is the same by a replan and by `unlit resume`, and names the card, the branch and what to do. |
| `R-CLAIMS` | When a replan is accepted the run's claims become those of the new plan and of the cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the card and the run. |
| `R-WAIT` | While the board cannot be planned no new card starts; the reason is recorded and commented once per distinct refusal, a held card's refusal being the same however old the holder's heartbeat is; the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with the same refusal the run ends `escalated` and can be resumed. No refusal waits without that limit. |
| `R-CONTROL` | The run's lease, heartbeat and control window are never interrupted by a replan. A pause, a cancel or an escalation wins over a replan. The run row stays `started` from start to end. |
| `R-ESCALATED` | Once a lane of the run has escalated, no lane yields for drift; a lane stops only before a card that is now out of play or finished. |
| `R-REPORT` | A run that planned again reports every card completed in every round once; its run-end total counts them; a refused end reports them; and when it ends, no story it left is recorded `started`. |
| `R-SCOPE` | Every milestone run has the feature; a story run and a card run plan once, as today. |
| `R-SAME` | No event kind, run status, command, exit code or stored field of a run changes; a run whose board did not change does exactly what it does today, but for the two resumes D12 names and a card whose missed mark is not built twice (`R-ONCE`). |
| `R-DOCS` | The README says what a running milestone takes from its board; the decisions of section 5 are an ADR. |

## 3. What is there today (read in the code)

### 3.1 Milestone 1, as built

- `LiveBoardService` (`runs/application/services/live_board_service.py`) re-reads the board at each pick through
  `BoardPreflightService.reread` and never looks inside a started milestone: `reread` keeps a started milestone's
  prefix and base and "it is never judged for its blockers, its shape, its stories' outside blockers or its claims".
  `board_plan_diff` gives nothing for an id in `started`. So the two levels do not meet: the board loop decides which
  milestone starts, and this milestone decides what a started milestone does. **`LiveBoardService`,
  `BoardPreflightService`, `BoardMilestoneService` and `BoardRunService` are not changed.** The old plan's task B6
  (the board loop resumes a replan) has nothing left to do.
- Adoption (`MilestoneStatuses.live_milestone_runs`, `milestone_is_open(also_open)`, `BoardPreflight.adopted`): an
  adopted milestone runs in another process. That process's own engine plans again; the adopting board run only asks
  `run_is_live`. A run that plans again stays live the whole time (section 6.3), so an adopter never sees it end
  between two plans.
- Stale documents and checkpoints: `LaneService._unless_stale` drops a checkpoint saved for another title or
  description, and `plan_check` deletes a plan or spec of another card text. Both read the card when it starts.
- The note card and the `Output: note` line: not touched.

### 3.2 What the engine already does that this design uses

| Fact | Where | Used for |
|---|---|---|
| The lane reads the card and its story from the board right before it starts the card. | `LaneService._run_subtask` | Behaviour 2 is already true: nothing to build but a test that pins it. |
| The walk gets the card text once, at its start. | `SubtaskDriveService.drive` | Behaviour 3: an edit cannot reach a walk in hand. |
| A status only a person sets (`merged`, `canceled`, `archived`) is never overwritten. | `workflow` `RollupService.set_status`, `missing_marks` | Behaviour 4: the card stays `canceled` when its walk ends. |
| A stopped lane keeps only its dependents from starting; every other lane goes on. | `SuperviseService`, `collect_outcomes` | A lane that yields does not disturb a card in hand. |
| A resume plans from the board, not from the recorded plan, and its preflight writes nothing, refreshes no git and reads no clock. | `MilestonePreflightService.preflight(resume_run_id=...)` | The replan is this very call (section 6.2). |
| A resume's claim check leaves out the run's own claims. | `RunRecords.live_claim(keys, excluding=run)` | The same call works from inside the live run. |
| `record_plan` writes only the rows of remaining subtasks, `pending`. | `PlanRecordService` | A second plan under the same hold never rewrites a `done` row. |
| A merged base that is already built merges nothing again. | `BasesService.build` | A lane that runs a second time (*tried*: one merge commit). |
| Pause and cancel reach the run through one window around the awaited work. | `RunRecords.controlled_async` | One window around all rounds (section 6.3). |

### 3.3 What is wrong today for this feature

Each of these is true on `dev` today for `unlit resume`, which plans from the board; a replan would meet them much
more often.

- **Branches come from titles.** `task_branch` derives a branch from the card's title and id, and `stack_bases` stacks
  each subtask on "the previous subtask in the full list, whatever its status". So after a title edit of a finished
  card, the next card would be stacked on a branch that does not exist.
- **A canceled card leaves the stack.** `flatten_milestone` drops a `canceled` card, so the card after it would be
  stacked on the card before it, and the canceled card's finished work would be lost from the stack.
- **A canceled middle card makes the board unsound.** `unchained_subtasks` counts only a live sibling as a link
  (README, "Checking a board"). *Tried:* a card canceled while it runs, then any replan, is refused with
  `CardShapeError` unless the plan keeps that card as a link.
- **A `done` story hides a new card, and breaks Integrate.** `remaining_subtasks` gives nothing for a `done` story,
  yet `story_tip` is the story's last card whatever its status. *Tried:* a card added under a `done` story is never
  built, and Integrate escalates with `story tip ... does not exist`.
- **A card set `done` by hand is a link with no branch.** *Tried:* with the middle card of a chain set `done` before
  it started, the next card's walk fails at `worktree` with `fatal: invalid reference`; with the last card, Integrate
  escalates with a missing tip.
- **Built work can leave the stack with no error.** *Tried:* with a new card put before a card already built, the new
  card is stacked on the card before, the built card's stack does not hold it, and the run ends `done`.
- **Claims are taken once.** `RunRecords.hold` takes its keys when the hold is entered and has no call to change them.
- **A `done` card is trusted as a link whoever built it.** *Tried:* a card built by another run on `main`, with a
  card after it, makes the next card stack on it, and the run ends `done` without the cards before it.

## 4. The model

- **In hand:** a subtask from the moment its lane starts it until its walk returns; a merged base while it is built;
  Integrate from its start to its end. Nothing in hand is interrupted.
- **Taken:** the subtasks this process has started. A taken card is never looked at again to decide a replan.
- **Pending work** of a board, compared with another: for each story, in order, its id, its `blocked_by` and the ids
  of its subtasks that are not taken and are not finished in both boards compared, each with whether it is finished; a
  story with none is left out. Titles, descriptions and the statuses of stories and of the milestone are not part of
  it.
- **Drift:** the pending work of the board differs from the pending work of the board as it was read for the plan in
  force. So a card added and already finished is drift, a card not taken that somebody finished is, and so is a finished
  card of an earlier run that somebody cancels or archives.
- **A pick:** the moment the run compares the two. There are two kinds: a lane, right before it starts a subtask or
  builds a merged base; the engine, after every lane has returned and before Integrate.
- **A replan:** the run plans its remaining cards again from the board, under the lease it holds, and runs its lanes
  again. A run may replan any number of times.

**Why this cannot mistake the run's own writes for a person's.** The run writes a status only on a card it took
(`in_progress`, `done`), on that card's ancestors by rollup, and through the mark repair on cards it has rows for.
Pending work leaves out taken cards and reads no story or milestone status, so those writes cannot change it, with one
harmless exception: in a run that was resumed, the mark repair may set `done` on a card an earlier process built and
whose mark the board had missed. This process did not take that card, so the run plans once more, to the same plan
(*tried*: one `board_replan` with nothing added or removed, and the card is not built again).
*Tried:* with the watch on in every milestone run of the test suite, every existing test but the guard test passes
unchanged (16 896 of them), and many assert the exact rows and events of a run; one spurious replan would fail them
(section 10).

## 5. Decisions

### D1. The run plans again inside itself; it is not stopped and resumed

Decision: the engine's lane stage becomes a loop. When a pick finds drift, lanes stop starting cards; when every lane
has returned, the engine asks the resume preflight for this very run, records the new plan rows under the lease it
already holds, and supervises the lanes again. Then Integrate, once.

Rejected: **the old design** (the run ends `stopped` with `"control": "replan"`, and the board loop resumes it). It
needs the lease released and taken again, which opens every question of a same-run resume from inside the board loop:
another process can take the run in the gap; an adopter sees the run end; the control window closes and a pause sent
in the gap is lost; the run-end comment and the `stopped` status reach `unlit watch` for a run nobody stopped; the
board loop needs a counter against resumes that make no progress. It also gives nothing to a plain `unlit run
--milestone`, which has no board loop. Rejected too: **replan only when every lane has finished** (cards added would
run after the cards planned before them, so an insert or a reorder is not honoured).

Consequences:

- One run id, one lease token, one heartbeat thread and one control window from start to end. `unlit watch` shows the
  run `started` throughout, with one `warning` per replan (*tried*, section 10).
- The claims of the hold must be changed in place, which the store cannot do today. Section 6.4 and D8.
- `LiveBoardService` is not touched, and plain milestone runs get the feature for free.

### D2. Drift is a difference in pending work, not a fingerprint of the tree

Decision: section 4. Text is not compared, because the lane already reads the text when it starts a card.

Rejected: the old fingerprint (title, description, status class, parent, edges per card, with rules for what the run
itself writes). It needs a list of exceptions for the run's own writes, and each one missed is a replan loop.

Consequence: a title edit of a card that has not started changes nothing until the card starts. Its branch keeps the
name of the last plan (old spec: "renaming the branch of a not-started card" was out of scope too).

### D3. One plan function for a replan and for `unlit resume`: the resume preflight

Decision: the replan calls `MilestonePreflightService.preflight(None, root=..., resume_run_id=<this run>, ...)` on a
worker thread. Every rule of D5 and the checks of D11 and D12 sit inside that preflight, for a resumed milestone run. So a
board the replan refuses is a board `unlit resume` refuses, for the same reason, and a plan the replan makes is the
plan a resume makes. The one difference in text is a held card (D4).

Rejected: a second, smaller check written for the replan, or a check that only the replan runs. The first version of
this spec had the "open card before built work" check in the replan only; the reviewer showed that the `unlit resume`
the run advises then planned the same board and lost the work.

Consequence: `unlit resume` of a milestone run changes for boards edited between the stop and the resume (section
8.1). *Tried:* no existing test pins the old results.

### D4. A board that cannot be planned is waited for, then escalated; one rule for every refusal

Decision: section 1. The wait is `BLOCKER_POLL_SECONDS` (60 s, the pause the owner confirmed) between reads, and
`BOARD_WAIT_POLLS = 30` reads. The count starts again when the refusal changes, because a changed refusal means a
person is working on the board. Two refusals are the same when their type and text are equal. A `ClaimedError` is
compared, recorded and commented as `card <id> is being driven by run <run>; wait for it, or unlit pause <run>`,
without the pid and the heartbeat age its message holds: the age changes between two reads, so with it the count
would start again and again, the wait would have no end, and each read could post a comment. The same rule holds for
every refusal of the plan: a misshapen board, a cycle, an
unreadable board, a milestone that left the board, built work that moved (D11), a done card that is no link (D12), a
card another live run holds (D9), a story blocked from outside, and a git error of the lookups of D12
(`WorkflowStepError`), which without this would end the run with no report.

Rejected: **go on with the old plan** (old spec, "ignored"): *tried*, a canceled card that leaves the chain unsound
would be built. **End the run at once:** adding a card and chaining it are two commands, so the board is unsound for a
moment in every ordinary edit. **Wait for ever, for any kind of refusal:** the second version waited without limit on
a parked story, and the reviewer showed two ways that never end (D9).

Consequences: a run can sit 30 minutes with no card running and no slot held. The end is the existing `escalated`
state, so `unlit watch`, the board loop and `unlit resume` need nothing new. No run of this design can wait for ever.

### D5. How a run that has rows reads the board when it plans

Decision: when a milestone run that has rows plans (a replan, or `unlit resume`), three rules read the board, and two
checks refuse what the rules cannot make safe (D11, D12):

1. **Kept.** A subtask whose row is `done` and whose card is now `canceled` or `archived` is planned as `done`: it
   stays a link of the chain and of the stack (`R-KEPT`). One exception, so that a run recorded before this feature
   still resumes: it is not kept when another `done` row of its story records the same base, because that run
   already built the next card around it. And a subtask whose row is `done` and whose card reads `in_progress` is
   planned as `done` (`R-ONCE`): the board missed the mark, which the walk writes as a best effort, and without this
   the card would be built a second time. A person who wants it built again sets it to `todo`.
2. **Branch.** The branch of a subtask whose row is `done` is the row's branch (`R-BRANCH`).
3. **Reopened.** A story whose card is `done` (not `merged`) and that holds an in-play subtask that is not finished
   is planned as `in_progress`, whatever its row says. When the plan is accepted, and before its rows are recorded,
   the run writes `in_progress` on that story's card, so the next plan, a resume after a crash and a fresh run all
   read the same board (`R-REOPEN`).

Rejected: **telling a reopened story from one a person closed by its row** (first version). The reviewer broke it
three ways: the story's row is not `done` when its last open card was canceled; the first replan rewrites the row
`pending`; a story finished before the run has no row. The price of the rule above: setting a story `done` by hand
does not skip its cards, which today it does on a resume. It never did safely: with the story's last card open,
Integrate escalates on the missing tip today. **Skipping a card set `done` by hand** (second version): see D12.
**Pinning the branch of a card an earlier run finished** (second version): cut; such a card renamed in the middle of
a run is caught by D12 when an unbuilt card would stack on it, with a text that names the branch that is missing.

Consequence: the story write of rule 3 is made by the engine, under the lease.

### D6. Every milestone run has it; nothing is opt-in at the command line

Decision: `bootstrap/` gives the engine the replan service, so every run that goes through
`MilestoneEngineService.run` with no story id has the watch. In code it is still opt-in by wiring:
`MilestoneEngineService(..., replans=None)`, `SuperviseService.supervise(..., watch=None)` and
`LaneService.run(..., watch=None)` behave exactly as today without it.

Rejected: a `live=True` argument passed down from the board run only (old spec). It is more code for less feature,
and a person who runs one milestone with `--milestone` edits its board just the same.

Consequence: one more board read (`tree` of the milestone) before each card starts, in every milestone run.

### D7. The card in hand is judged when it ends, by its own lane

Decision: after a `done` drive the lane reads the card and its story once more and compares them with what it read
before the drive. No watch and no shared state is needed for behaviours 3 and 4.

Rejected: the old `board_ongoing_edit` notice "at the first pick that sees it". It needs the watch to remember each
started card's text for one early line in the event stream; the comment the owner asked for is written at the end
either way.

### D8. A replan moves the claims, in one step, under the lease it holds

Decision (the owner's, through the coordinator, overruling the first version): `runstore` gains one use case,
`SwapClaims(token, claims)`: in one write transaction, fenced by the hold's lease, the claims of the hold become
exactly `claims`; if another run's live lease holds one of them, nothing changes and the answer is `ClaimHeld` with
the holder. `runs` reaches it as `RunRecords.reclaim(token, claims)`. The replan calls it with the new plan's keys
and the keys of the cards the run has taken (a finished card keeps its claim), before it answers.

Rejected: **leaving added cards unclaimed until the next resume** (first version): two runs could build the same card
on the same branch. **Releasing the hold and taking a new one:** the token would change under the poster, the control
window and the heartbeat, which is the same-run resume D1 avoids. **The cheap guard** (`--card` asks `live_claim` for
its story and milestone, `--story` for its milestone): it stops a second run from starting inside a running
milestone, but a card moved between two running milestones would stay claimed by the one it left until that run ends, and
the receiver would then end `escalated` (D9) however long it waited.

Cost: three cards (the store's adapters; the use case and its result table; the port and adapter of `runs`), and a
few lines of the replan. No event kind is added: a swap writes rows of `run_claims` only, and a refused one is
recorded by the replan as a `warning` notice.

### D9. A card another run holds is a refusal like any other; nothing is parked

Decision: when the preflight's claim check or the swap finds a key another live run holds, or a story is blocked by
an open card outside the milestone, the plan is refused (D4): the whole run starts nothing, the comment names the
card and the run that holds it, and after 30 reads the run ends `escalated`, whatever the holder's heartbeat does in
between (D4).

Rejected: **parking** (second version): the held card's story and its dependents were left out, the rest ran, and
the run waited without limit when only parked stories were left. The reviewer found a crash (a cancel while a story
was parked) and two waits that never end (two milestones that wait on each other; an outside card nobody runs). Each
has a fix, but the fixes need the run to know whether the holder is itself waiting on this run. The owner's four
behaviours do not mention cards another run holds, and waiting then escalating loses nothing, hangs nothing and
builds nothing twice.

Consequences: while one card is held, the stories that do not depend on it do not go on either. A card moved between
two running milestones holds the receiver until the sender's next card boundary, where the sender plans again and
releases it (D8); if that takes more than 30 minutes the receiver ends `escalated` and is resumed. Two milestones that
wait on each other both end `escalated` after 30 minutes. So do two runs that swapped a card with each other: a
refused read changes no claim, so each keeps the card the other needs. The run that ends frees its cards, and
`unlit resume` of both then goes on. *Tried:* a held card that is freed after two reads is then
claimed and built; one never freed ends the run `escalated` with `card <id> is being driven by run <other>`; a
cancel during that wait ends the run `canceled` with its report.

### D10. After an escalation, healthy stories finish on the plan they have

Decision (the owner's, through the coordinator): when a lane escalates, the watch stops asking for a replan, also one
already asked for. From then a pick answers yes, except before a card that is now out of play or finished: that lane
stops there. The run ends `escalated` as today, and the resume plans from the board.

Rejected: yielding as usual. Any edit would then stop every healthy story at its next card, for a replan that cannot
happen in a run that is about to end `escalated`.

### D11. Built work must stay where it was built

Decision: in a plan of a resumed milestone run, for each subtask whose row is `done` and whose story is still planned,
the plan is refused with `CardShapeError("built work: ...")` (`R-BUILT`) when:

- the card is under another story of the plan, or under another milestone of the board; or
- an open card stands before it in its story: a new card put there, or a built card set back to `todo`; or
- it is not the first subtask of its story, and the card before it in the plan is not the one its recorded base names:
  the row's `base_branch` does not end with that card's short id.

These are the ways finished work could leave the stack: a new card put before a built card, two built cards swapped, a
built card moved away, a built card built again under the cards that stand on it. *Tried:* the reviewer's case (`a1`
and `a2` built, their order swapped, `a4` added) is refused, and `unlit resume` raises the same text; a built card set
back to `todo` with a built card after it, and a built card moved to another milestone, are refused (section 10.4).

A built card set back to `todo` with no built card after it is built again at the next plan, as today. While its
story's lane still runs, the mark repair sets such a card `done` again when the lane ends, as today.

The comparison is by the card's short id, not by the whole branch name, so a card before it that an earlier run
finished and a person renamed since does not refuse the plan. A built card that is on the board no more, or that is
canceled and not kept (D5 rule 1), is not judged. *Tried:* both resumes the reviewer found refused are planned.

The first card of a story is left out on purpose: its base is the story's root, which moves when a blocker story gets
a new last card. That is an ordinary edit and it loses nothing, because Integrate merges every story's tip. The same
exception lets a new `blocked_by` edge onto a started story through: the story keeps the root it was started on, and
its merged base, if it has one, is not built again (the lane builds a base only before the story's first card). The
README says so; there is no notice for it.

Rejected: `behind_built_work` (first version), which named one of these cases and ran only in the replan.
**Supporting the edits** by building the stack again: finished commits would have to be moved.

### D12. A finished card this run did not build must be a real link, or the plan is refused

Decision: in a plan of a resumed milestone run, every finished subtask with no `done` row in this run is looked up in
git. Its branch exists when `origin/<branch>` or the local branch does; it is read from `origin/<branch>` when that
resolves, as the next card's worktree is cut from it.

- **The branch is missing.** Refused when the next subtask of its story is not finished (an unbuilt card would stack on
  it), or when it is the last subtask of a story this run has a row for. The text says to cancel the card. Otherwise it
  is left to Integrate, as today.
- **The branch exists.** It must hold the branch, local or on `origin`, of the nearest card before it in its story whose
  branch exists. When no card before it has a branch, it passes. Otherwise it is refused, and the text names the branch
  to merge into it, or the card to cancel.

A refusal is `CardShapeError("stack: ...")` (`R-LINK`). Every such card is looked up, not only the last one: *tried*,
with `a3` built on `main` and `a4` built on `a3`, both by other runs, a look at `a4` alone passes and the run ends `done`
without `a1` and `a2`.

This covers what the reviewer reproduced: a card built by a `--card` run on `main` while the milestone ran (its
branch does not hold the card before it); a card built under another prefix (its branch under this prefix does not
exist); a card set `done` by hand with nothing built (no branch).

Rejected: **skipping the card** when it has no branch anywhere (second version, and the reviewer's proposal for one
of three outcomes). A skip is a guess at what the person meant, and it needs a third outcome and a lookup over every
prefix. The refusal says in one line what to do, and the owner's four behaviours name "cancel", not "set done".
**Trusting every `done` card** (first version): the run ended `done` without two cards' work.

**Refusing every missing branch** (third version): an earlier run's cards are finished work whose branches a person may
have deleted, renamed or left only on `origin`, and `unlit resume` plans on them today.

Consequences: setting a card `done` by hand to skip it no longer works in the middle of a run or before a resume;
the run waits and says to cancel it. The preflight of a resumed milestone run makes a few git lookups for each finished
card this run did not build, and none for a card it built. *Tried:* a card a person finished by hand on its own branch,
cut from the card before it, passes and the next card stacks on it; the whole existing suite passes with the check in
every resume.

Two resumes that go further on `dev` today stay refused, and the text says what to do: a card finished under another
`--branch-prefix` with an unbuilt card after it (today that card fails at its worktree, and the other stories go on); a
card of an earlier run fixed on its branch after the next card was built on it (today the run ends `done` and the fix
is in no integrated branch).

## 6. The design

All paths are under `unlit/modules/runs/` unless they start with `unlit/` or `tests/`. Short names: `L` =
`application/logic`, `S` = `application/services`.

### 6.1 Pure rules (`L`, unit-tested)

- `L/pending_work.py`: `drifted(before, after, taken) -> bool` over two censuses of boards, by their pending work
  (section 4), and `plan_changes(before, after, taken) -> {"added": [ids], "removed": [ids]}` over the remaining
  subtasks of two **plans** (not of the raw board),
  for the notice: a card is `added` only when the new plan will build it.
- `domain/census.py`: `SubtaskPlan` gains `branch: str | None = None`, the recorded branch of a built subtask;
  `RecordedWork(branches, kept, stories)`: the subtasks whose row is `done`, each with its recorded branch, those of them
  D5 rule 1 keeps when canceled, and the stories the run has a row for; `StackLink(card, before, needed)`: a card D12
  looks up, the cards before it, nearest first, and whether its missing branch is refused.
- `L/stack_geometry.py`: `subtask_branch` answers `subtask.branch` when it is set, else the derived branch. Every
  base, tip, claim key and integrate order goes through this one function, so they all follow.
- `L/flatten_milestone.py`: `flatten_milestone(root, branches=None)`: a subtask whose id is a key of `branches`
  carries that branch. Without it it answers what it answers today.
- `L/recorded_work.py`: `recorded_work(run) -> RecordedWork`, from the run's rows; the rows of the story `integrate`
  are left out (its subtasks are named by story ids).
- `L/built_tree.py`: `built_tree(root, recorded) -> CardNode`: rules 1 and 3 of D5 as a new tree; the board's tree is
  not changed. The shape check and the census both read this tree, so a kept card is a link for both.
  `reopened_stories(root) -> list[str]`: the stories of the raw tree rule 3 opens.
- `L/built_work.py`: `built_work_problems(census, run, elsewhere) -> list[str]` (D11); `elsewhere` holds the ids of the
  board's cards outside the milestone.
- `L/stack_links.py`: `links_to_check(census, recorded) -> list[StackLink]`: every finished subtask this run did not build
  (D12).
- `L/refusal_text.py`: `refusal_text(error) -> str`: `<type>: <message>`, and for a `ClaimedError` the text of D4,
  without the pid and the heartbeat age.
- `L/carried_outcomes.py`: `carried_outcomes(earlier, latest, stories) -> list[LaneOutcome]`: the outcomes of the last
  round, each with what its story completed and warned in earlier rounds put first. A story only earlier rounds hold:
  kept when `done`; a `done` outcome with no subtask when it had yielded and has nothing left; dropped when it was
  `pending`, or when the story is not in `stories` (the last plan) and completed nothing.
- `L/run_total.py`: `run_total(stories, completed) -> int`: the distinct subtasks of the last plan and of `completed`.
- `L/replan_comments.py`: `compose_board_refused`, keyed by the lease token and the text, as the run-end comment is
  keyed by the token, so a resumed run posts its own. `L/in_hand_comments.py`: `changed_fields`,
  `compose_edited_while_running`, `compose_canceled_while_running`, `compose_story_canceled_while_running`.

### 6.2 Services

**`S/milestone_preflight_service.py`** (changed). For a resumed milestone run, in this order: the tree is read;
`recorded_work(resumed)`; `built_tree(tree, recorded)` gives the tree that is judged for shape; the census is
`flatten_milestone(tree, recorded.branches)`; `built_work_problems`, given the ids of the `roots` read that are outside
the tree, refuses (D11); the cards of `links_to_check` are looked up through `StoryCensusService.unlinked` and any it
names refuses (D12); then the claim check, as today. The
answer's `milestone_card` is the node the tree read answered, raw, for every run (today it is the node of the `roots`
read made a moment earlier; same card, read once more). A fresh run and a resumed story run plan as today. The
preflight still writes nothing.

**`S/story_census_service.py`** (changed): `unlinked(root, links, *, branch_prefix) -> list[str]`: one problem text
for each
`StackLink` that fails D12: its branch is missing and `needed`, or it exists and does not hold the branch of the nearest
card before it whose branch exists (`ref_exists` for `refs/remotes/origin/<branch>` and `refs/heads/<branch>`; `merge-base
--is-ancestor` through `WorkflowSteps.run_git`).

**`S/repository_upkeep_service.py`** (changed): `reopen_stories(story_ids, root) -> list[str]`: writes `in_progress`
on each through `WorkflowSteps.set_card_status` (which rolls the milestone up); a board refusal is a warning.

**`S/plan_watch_service.py`** (new): `PlanWatchService(board, root, milestone)`, one per run, safe from several
threads. `milestone` is the raw node the plan was made from.

- `pick(subtask_id | None) -> bool`. Once a pick answered `False` for drift, every pick answers `False` until
  `replanned`. Otherwise it reads `board.tree(milestone.id)`, flattens it and compares its pending work with that of
  the node it holds (`drifted`). Equal: the subtask, when one is named, becomes taken, and the answer is `True`.
  Different, or a
  `CensusOrderError` from the flatten: `False`. A `BoardError` propagates, as the card read that follows would.
- `asked`, `taken`; `replanned(milestone)`: the node the watch compares against from now on.
- `settle()`: D10. The watch stops asking; from then `pick(subtask_id)` answers `False` only when that subtask's
  card is out of play or finished in the tree it reads, and is never sticky.

The watch compares the board with the board (both sides are a flatten of the raw tree), never with the plan's census.
So the rules of D5 cannot themselves read as drift.

**`S/story_recorder_service.py`** (changed): `yielded(subtask_id) -> LaneOutcome`: the `stopped` outcome before that
subtask, with nothing written.

**`S/lane_service.py`** (changed), `run(..., watch=None)`:

- a merged base is built only before the first subtask of the story, with or without a watch: a story whose first
  card is finished stacks on its cards, not on its base (today the base is merged again each time the lane runs);
- before the merged base and before each subtask, after the stop check and before the card is read: `watch.pick`; on
  `False` the lane raises `LaneStopped(recorder.yielded(<subtask>))`, nothing read, written or driven. A base-only
  lane has no pick;
- after a `done` drive is recorded (`R-EDITED`, `R-KEPT`): the card and its story are read again. A changed title or
  description records a `warning` notice `card_edited_while_running` (`fields`) and posts the review comment. A card
  now out of play records `card_canceled_while_running` (`status`, `branch`) and posts the comment that names the
  branch, says the work is kept, and gives the one way to drop it: revert its commits in a later card, or start a
  new run without it. A story now out of play posts the comment that the story's branches are kept and not
  integrated. A `BoardError` of this re-read is one more warning; the card stays `done`.

**`S/supervise_service.py`** (changed), `supervise(..., watch=None)`: hands the watch to every lane; a lane that
raises `LaneEscalated` calls `watch.settle()` before the exception goes on (`R-ESCALATED`). The wait for a slot is
not touched: a lane that waits for a slot yields when it gets one (section 16 says why that is enough).

**`S/replan_service.py`** (new): `ReplanService(preflight, board, records, pause, watches, clock)`; `watches` builds
a `PlanWatchService` (`bootstrap/` passes the class: a service may not build another service, `xarch` rule
`parts.services.holds.classes.built_by`, *tried*).

- `watch(pre) -> PlanWatchService`.
- `async replan(pre, watch, stop, poster, *, commands, allow_no_verification)` answers one of:
  - `pre` itself, when the watch did not ask and one last pick (the pick before Integrate) finds no drift. A
    `BoardError` of that pick is a refused read, below;
  - a new `MilestonePreflight`: `pre` with `milestone_card`, `plan`, `levels`, `tips` and `keys` taken from the
    resume preflight. `resumed`, `run_record` and everything else stay `pre`'s, so the report says `resumed` only for
    a real resume;
  - `PlanRefused(detail)` (a new frozen value in `domain/preflight.py`) after `BOARD_WAIT_POLLS` reads with the same
    refusal;
  - `None` when a stop was requested before a read.
- One read: the resume preflight, on a worker thread; then `records.reclaim(token, <the new plan's keys and the key
  of each taken card>)`. A `ClaimHeldError` of the swap is raised as `ClaimedError`, the clock read once.
- An accepted read: the notice `board_replan` (`added`, `removed`), `watch.replanned(new.milestone_card)`, and the
  answer.
- A refused read (`BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`,
  `ClaimedError`, `NotResumableError`, `WorkflowStepError`): the notice `board_change_refused` and the comment
  `compose_board_refused`, once per distinct `refusal_text`; the count of reads starts again when that text changes; then
  `pause(BLOCKER_POLL_SECONDS)`. Any other exception propagates.

**`S/milestone_engine_service.py`** (changed): `__init__(..., replans: ReplanService | None = None)`.

- `recorded`, on a resume of a milestone run: before `record_plan`, `upkeep.reopen_stories(reopened_stories(
  pre.milestone_card), pre.root)` (D5 rule 3).
- `run`, for a run with `replans` and no story id: the work given to `controlled_async` is a loop:
  1. build the supervisor plan from the preflight and rows in force. Its `checkpoints` are those of the recorded
     stage less the cards taken so far and the bases built so far, so a checkpoint is continued at most once;
  2. supervise the lanes with the watch; fold the outcomes with `carried_outcomes`;
  3. a requested stop or an escalated outcome ends the loop;
  4. `replans.replan(...)`: the same `pre` ends the loop (Integrate follows); `None` ends it; `PlanRefused` ends it;
     a new preflight: `reopen_stories`, then `record_plan`, then `reroll_stale_stories` (for a story whose last open
     card was canceled), their warnings kept, and the loop goes to 1. The rows in force are the earlier rounds' rows
     with the new plan's rows over them, so a row an outcome names is always there.
- At every end: the story row of each `stopped` outcome is written `stopped`, and that of a story that yielded and
  has nothing left is written `done`, so a run that ended holds no story it left `started`. The run-end comment's
  total is `run_total` of the last plan and the completed cards.

**The `PlanRefused` end.** The run row is written `escalated`; the report is `{"escalated": true, "phase":
"replan", "story": null, "files": [], "detail", "run_id", "completed", "warnings"}`: `integrate_escalated_payload`
of `IntegrateEscalation(None, (), <detail>, phase="replan")` with `completed` added. `compose_run_end` reads `phase
== "replan"` as "the board could not be planned" and gives `unlit resume <run>` as the next command (today every
payload with `phase` and no `failed_phase` reads "integrate failed" and gives the relaunch command).

**`runstore`** (changed, D8): `DbLeases.replace_claims`, `DbRunStore.replace_claims` (fenced by the lease),
`Lease.reclaim`, `DbRunHolds.reclaim`, the port `RunHolds.reclaim`, `HoldService.reclaim`, the command `SwapClaims`,
the result `SwapClaimsResult = ClaimsSwapped | ClaimHeld | HoldRefused` and the controller's `swap_claims`.
**`runs`**: `RunRecords.reclaim(token, claims)`, raising `ClaimHeldError`; `adapters/runstore_run_records.py` fills it.

### 6.3 The hard cases

**A resume of the same run from inside the board loop.** There is none (D1). What that removes:

| Concern | In this design |
|---|---|
| Lease | Held by one `hold` from the recorded stage to the report. `unlit resume <run>` typed meanwhile is refused with `RunIsLiveError`, as for any live run. |
| Heartbeat | The hold's thread beats through every round and every wait; a waiting run stays live. |
| Claims | Changed in place by the swap, in one transaction fenced by the same token (D8). There is no moment at which the run holds no claim. |
| Control window | One `controlled_async` around the whole loop. *Tried:* a pause and a cancel sent while the run waits for the board end it `stopped` and `canceled`. |
| Adopted runs | The process that owns the run plans again. An adopter polls `run_is_live`, which stays true. |
| A board re-read at the same time | `reread` only reads, and never judges a started milestone. The watch and the preflight only read. The writers are `record_plan`, into the run's own rows, the claim swap, and the story write of D5 rule 3, which pending work does not read. |
| Start-up lock (`MilestoneRunService._starting`) | Not taken by a replan: it refreshes no git. |
| Slots shared with other milestones | Not touched. A lane that waits for a slot yields when it gets one. In a board run another milestone's lanes may take the slots the yielded lanes gave back, so the replan can be late by one of their stories. Nothing is lost (section 16). |

**A pause, a cancel, a crash or a usage limit during a replan.**

- *Pause or cancel while lanes drain:* as today; the cards in hand park at their next phase boundary. The yielded
  lanes are `stopped` outcomes "before" their next card, as a lane that saw the stop before a subtask is today, and
  their story rows are written `stopped` when the run ends.
- *Pause or cancel while the run waits for the board, or for a card another run holds:* seen after the pause in
  flight, so at
  most 60 s later. The run ends `stopped` or `canceled` with the usual report.
- *An escalation in a card in hand:* D10; the run ends `escalated`, and `unlit resume` plans from the board.
- *Crash or kill between the rounds, in the middle of `record_plan`, or after the claim swap:* the run row is
  `started` and the lease goes stale. `unlit resume` takes over, plans from the board with the same rules (D3), and
  takes the claims of its plan. Nothing a replan wrote misleads it: rows half written are `pending` rows of
  remaining cards, no `done` row is ever rewritten, and no rule of D5 reads a story row. A story opened on the board
  (rule 3) with its card not yet built is simply an open story.
- *Usage limit:* a card that waits for the limit inside a step is still in hand, so the replan waits for it
  (`max_limit_wait_hours` bounds that wait as today). A replan itself launches no agent and cannot hit a limit.

**Replan loops that make no progress.** A round starts only when the board's pending work differs from that of the
node the watch holds, and the watch takes the new node at every replan; so a second round needs a second change by a
person, but for the one plan to the same plan of section 4. Every refusal is bounded by `BOARD_WAIT_POLLS` (D4), so no
wait is without end. No counter such as
`MAX_IDLE_REPLANS` is needed.

**Two milestones that wait on each other** (milestone N blocked by M on the board; a story of M blocked by a card
of N): M's replan is refused with `StoryBlockedError`, M ends `escalated` after 30 reads, the board loop then reads
N as blocked, and the board run ends. Nothing waits for ever.

**The cost of a replan, plainly.** Once a pick finds drift, no lane starts anything until the slowest card in hand
ends. With several lanes, the free lanes idle for that time.

### 6.4 Claims

- The run's claims are those of its plan and of the cards it took: the milestone card, every story it plans, every
  remaining subtask, every subtask it started, the integrate branch. A replan makes them so again with one swap
  (D8): keys of cards that left are released, keys of cards that joined are taken, and a key that stays is never
  dropped in between.
- Two milestone runs and a card moved from the first to the second: the second is refused and waits (D9); the first
  drops the card at its next replan and releases its key; the second's next read takes it (*tried* with a stand-in
  for the first run's lease: nothing new is launched while it is held, two pauses of 60.0 pass, the key is then this
  run's and the card is built; the key of a card canceled in the same replan is gone, the key of a built card stays).
- A `--card` or `--story` run started on a card this run plans is refused with `ClaimedError`, as today for the
  cards planned at the start.

- Two milestone runs that each receive a card from the other: each is refused, a refused read swaps nothing, so both
  keep the card the other needs and both end `escalated` after 30 reads. A resume of each then plans (*tried* to the two
  `escalated` ends; the resumes are read, not run).

## 7. Notices and comments

Notices are `warning` events with `code` and `text`; no new event kind.

| Code | Extra keys | When | Comment |
|---|---|---|---|
| `board_replan` | `added`, `removed` | the run planned again | none |
| `board_change_refused` | none | first read with this refusal (D4) | milestone card: the refusal, that no new card starts, that the board is read every minute, and `unlit resume <run>` after 30 minutes |
| `card_edited_while_running` | `fields` | a card's text differs when its walk ends | the card: `unlit: review needed, this card was edited while it was built`, with the fields |
| `card_canceled_while_running` | `status`, `branch` | a card is out of play when its walk ends | the card: the work is kept on `<branch>` because later cards build on it; to drop it, revert its commits in a later card or start a new run without it |
| (none) | | a card's story is out of play when its walk ends | the card: the story's branches are kept and not integrated |

## 8. Contracts

### 8.1 That change (each named in a task, with its tests)

| Contract | Change |
|---|---|
| `flatten_milestone` | takes `branches`; unchanged without it |
| `SubtaskPlan`, `subtask_branch` | a set `branch` wins over the derived one |
| `MilestonePreflightService.preflight`, resumed milestone run | the rules of D5 and the refusals of D11 and D12. What `unlit resume` did before: a finished card canceled since left the stack; a finished card renamed since moved its branch name; a card under a `done` story was not planned and broke Integrate; a `done` card with no branch, or built elsewhere, was a link; built work that moved was planned as the board said. a built card whose `done` mark the board missed was built again. It now looks up in git each finished card the run did not build, and raises a git error of those lookups |
| `MilestonePreflight` | `milestone_card` is the node of the tree read |
| `MilestoneEngineService.recorded` | a resume writes a reopened story `in_progress` before the plan rows |
| `MilestoneEngineService` | takes `replans`; `run` may supervise more than once; the `PlanRefused` end; story rows written at a run's end |
| `LaneService.run` | takes `watch`; a merged base is built only before the story's first card |
| `SuperviseService.supervise` | takes `watch`; unchanged without it |
| `StoryRecorderService` | gains `yielded` |
| `compose_run_end` | reads `phase == "replan"` |
| `runstore` contract | one more command and result union (`SwapClaims`); `RunHolds` and `RunRecords` gain `reclaim` |
| `tests/modules/runs/application/wired.py` | `Wired.engine` builds the engine with a `ReplanService`, as `bootstrap/` does |
| README, "What a run claims" | the sentence that a story added after the start is not claimed and can be run beside becomes false |

### 8.2 That hold

| Contract | Why it holds |
|---|---|
| Stored rows of a run, the two record sets of `runs` and `runstore`, the journal, the thirteen event kinds | no task names `runs/domain/models.py`, `runstore/domain/run_config.py`, `run_tree.py` or `journal.py`. The swap writes `run_claims` rows of the shape that exists |
| A run recorded before this feature reads and resumes | nothing new is read from a run but rows that exist today (`status`, `branch`, `base_branch`); a run whose board nobody edited plans as before (tests of tasks A4 and A6; the two exceptions are named in D12) |
| The `am` recordings | not touched; they are read by tests this milestone does not edit |
| A run whose board does not change | *tried*: every existing test but the guard test passes with all of it on everywhere |
| Board runs | `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py` are in no task |
| Story and card runs | the engine builds no watch for a run with a story id; `CardRunService` has no lane |
| The profile, the guards, the gates, existing tests | no task names `architecture/`, `tests/architecture/`, `ruff.toml` or `pyproject.toml`; no existing assertion is edited |

## 9. What the user sees, case by case

"The run" is any milestone run: `unlit run --milestone`, one milestone of `unlit run --board`, a detached one, or one
continued with `unlit resume`.

| You do | The run does |
|---|---|
| Add a subtask to a story, chained after an existing one | Cards in hand finish. Then the run plans again and builds the new card in its place in the chain. `unlit watch` shows one `board_replan` warning that names it. |
| Add a subtask and forget to chain it | No new card starts. The milestone card gets a comment with the shape error. Chain it and the run goes on within a minute. After 30 minutes it ends `escalated`; fix the board and `unlit resume`. |
| Add a story with subtasks | As a new subtask; the story runs in the level its `blocked_by` gives. |
| Add a subtask under a story that is `done` | It is built. The story turns `in_progress` when the run plans, then `done` again. |
| Cancel a card that has not started, last of its chain | It is never built. |
| Cancel a card in the middle of a chain | The board is unsound until the next card is blocked by the card before (as today, README "Checking a board"). The run waits as above, then builds the next card on the card before. |
| Set a card that has not started `done` by hand | **Refused** when a card comes after it or it is the last of its story: the run waits and the comment says its branch does not exist and to cancel the card instead. If you really built it by hand on its branch, on top of the card before it, it is taken as built. If its branch is there but does not hold the card before it, the comment says which branch to merge into which. |
| Cancel a story that has not started | It is never built, and not integrated. |
| Set a story `done` by hand while it has open cards | Its cards are built all the same, and the story is opened again. Cancel the story to skip it. |
| Reorder cards that have not started | They are built in the new order, each stacked on the one before. |
| Put a card in front of one already built, swap two built cards, move a built card to another story or another milestone | **Refused.** The run waits as for an unsound board, and the comment names the card and where it now stands. `unlit resume` refuses the same way. Put the cards back. If the move is the only edit and the run already took the card, the run does not plan again: it keeps the card in its stack, and the run that received it refuses the card, whose branch it does not have. |
| Block a story that already started by another story | The edge is not acted on: the story keeps the root it started on. Integrate still merges both stories. |
| Move a card that has not started to another milestone that also runs | The run it left drops it at its next replan and frees it. The run that receives it is refused meanwhile: it starts nothing, names the card and the other run, and goes on when the card is free; after 30 minutes it ends `escalated`. Two runs that each receive a card of the other both end `escalated`; resume them. |
| Start `unlit run --card` or `--story` on a card the run plans | Refused with `ClaimedError`, also for a card the run took in a replan. |
| Add a card to the run while a `--card` run builds that card | Refused while that run is live, as above. When it has ended, the card is `done`: it is taken as built, and integrated, only if its branch holds the card before it; else refused, and you merge the branch the comment names, or cancel the card. This holds also when the card was added and finished between two looks at the board. |
| Edit the text of a card that has not started | Nothing happens now. The card is built from the new text. A stale plan, spec or checkpoint of it is dropped (milestone 1). Its branch keeps the name it was planned with. |
| Edit the text of the card being built | It goes on with the text it started with, ends `done`, and gets `review needed, this card was edited while it was built`. |
| Cancel or archive a card an earlier run finished | The run plans again without it. When a card stands after it in its chain, the board is unsound until that card is chained to the one before, and it is refused when this run built that card on it (D11). Leave finished cards as they are while the milestone runs. |
| Rename a finished card | Nothing; the cards after it keep stacking on its branch. |
| Cancel the card being built | It goes on, its work stays in the stack and is integrated, the card stays `canceled`, and a comment names the branch and how to drop the work (revert it in a later card, or start a new run). Leave its `blocked_by` edges as they are. |
| Cancel the story of the card being built | That card ends as planned; no other card of the story starts; the story's branches are kept and not integrated; the card says so. |
| Set a card the run built back to `todo` | Built again the next time the run plans when no built card comes after it, as a resume does today. **Refused** when one does: set it `done` again, and add a new card after the built ones for the rework. While its story's lane still runs, the run sets it `done` again itself. |
| Nothing, but the board missed the `done` mark of a card | The card is not built again; the mark is written when its story's lane ends. |
| Delete or rename the branch of a card an earlier run finished, or keep it only on `origin` | As today when the next card is finished too, or `origin` has it. A deleted or renamed branch under a card that is not built is refused, naming the branch. |
| Change the board after one story escalated | The other stories finish what they planned, and stop only before a card that is now canceled or `done`. The resume plans from the board. |
| Change anything after Integrate started | Not seen. The run ends; the next run takes it. |
| `unlit pause` or `unlit cancel` at any moment | As today. While the run waits for the board it takes up to a minute. |
| Run `unlit run --story` or `--card` and change the board | Nothing new: the run builds what it planned. A story run reads each card's text when it starts it, as today. |

## 10. What was tried, and its output

Four prototypes, each in a worktree of `df2f3caf` under `~/.cache/`, removed afterwards; nothing of them is on a branch.
The first three are the design session's, the fourth is the reviewer's (10.4). None was held to the gates: no unit
tests, no docstrings, a few `ruff` findings.

### 10.1 The first version (commit `5beafce3` of this file)

| # | What | Output |
|---|---|---|
| 1 | The recorded-work rules in the resume preflight only | `uv run pytest -q -n 4 tests/modules/runs tests/acceptance`: **4357 passed in 121 s** |
| 2 | Everything, the watch wired into `bootstrap/app.py` and `wired.py` for every milestone run | `uv run pytest -q -n 4`: **16910 passed, 1 failed in 219 s**: 14 new tests and 16 896 existing ones; the one failure is `tests/architecture/test_rules.py`, for the missing unit tests |
| 3 | `uv run xarch check --strict` | `services/ of modules/runs builds PlanWatchService, a class of services/ of modules/runs, which only bootstrap/ may build (parts.services.holds.classes.built_by)`; gone once `bootstrap/` hands the class in |
| 4 | Fourteen integration tests over `wired` and the scripted agent, the board changed by the real CLI from inside a card's `implement` | **14 passed in 6.0 s** |

The fourteen: a card added to a running story is run by the same run, the run row written `started` then `done` only;
a card inserted before a card not started runs in the new order; a canceled card not started is never launched; a
card canceled while it runs stays `canceled` and the next card's base is its branch; a card renamed while it runs
keeps its branch as the next card's base; an unsound board is waited for (two pauses of 60.0, then `done`); a board
never fixed ends `escalated` with `"phase": "replan"`, and `unlit resume` after the fix ends `done`; a pause and a
cancel during the wait end the run `stopped` and `canceled`; with two lanes each of five cards is launched once and
`completed` holds all five; a story on a merged base is planned again with one merge commit on its base; a story run
launches only what it planned; a board run (`LiveBoardService` unchanged) ends `ok` with `"changes": []`.

The events of the first of them, as `unlit watch` would show them (kind, story, card, status or code):

```
run_upsert started
story_upsert A pending · subtask_upsert a1 pending · subtask_upsert a2 pending · story_upsert B pending · subtask_upsert b1 pending
subtask_upsert a1 started · story_upsert A started · subtask_upsert a1 done
story_upsert A pending · subtask_upsert a2 pending · subtask_upsert a3 pending · story_upsert B pending · subtask_upsert b1 pending
warning board_replan
subtask_upsert a2 started · story_upsert A started · subtask_upsert a2 done · subtask_upsert a3 started · subtask_upsert a3 done · story_upsert A done
subtask_upsert b1 started · story_upsert B started · subtask_upsert b1 done · story_upsert B done
story_upsert integrate started · subtask_upsert integrate/B started, done · story_upsert integrate done
run_upsert done
```

### 10.2 The reviewer's faults, reproduced, then the revised rules

The first version was built again as committed, and the reviewer's scenarios were written as tests over it. **Six of
six reproduced:**

| Scenario | Output on the first version |
|---|---|
| B1, a card replaces the last open card (`a2` canceled while `a1` is built, `a3` added later) | `'escalated': True, 'phase': 'integrate', 'detail': 'cannot integrate into m3-integrate: story tip m3/task-a3-0000000b does not exist'`; `a3` left `todo` |
| B1, a second replan before the added card starts | the same, for `m3/task-a2-0000000b` |
| B1, a card under a story finished before the run | the same, for `m3/task-a2-00000009` |
| B2, the middle card set `done` by hand | `'failed_phase': 'worktree', 'detail': "GitError: fatal: invalid reference: m3/task-a2-00000005 ..."` |
| B2, the last card set `done` by hand | `'phase': 'integrate', ... 'story tip m3/task-a2-00000005 does not exist'` |
| B4, a card put before a built card | `'done': True`, all four cards completed, the new card stacked on `a1` beside `a2` |

Then the rules of D5, D8, D9 and D11 were built into the same worktree (the swap through every layer of `runstore`
down to one transaction in `DbLeases`), and the scenarios run again with five more:

| Scenario | Output on the revised rules |
|---|---|
| The three of B1 | `done`; the added card `done`; in the second, both replans happen before `a2` starts |
| B2, middle card set `done` | `done`; launched `a1`, `a3`; the base of `a3` is the branch of `a1` |
| B2, last card set `done` | `done`; the integration merged `m3/task-a1-...` |
| B4, a card put before a built card | `'escalated': True, 'phase': 'replan', 'detail': 'CardShapeError: built work: card 00000005-... was built on m3/task-a1-00000004 and the board now puts it on m3/task-ax-0000000a'`; nothing launched after `a2` |
| B5, `unlit resume` of that run with the board not fixed | raises `CardShapeError` with the same text |
| B4, the reviewer's own (`a1`, `a2` built, swapped, `a4` added) | `'detail': 'CardShapeError: built work: card 00000004-... was built on main and the board now puts it on m3/task-a2-00000005'`; launched `a1`, `a2` only |
| B3, a card another live run holds (a lease and a claim row of another run, its pid alive) | launched `a1`, `b1`, `a2`, `a3`; while it was held: `WAIT ['a1', 'b1'] other-run`, twice, 60.0 each; once freed the claim row of the card names this run and the card is built; `done` |
| B3, a replan releases the claim of a card that left | the key is in `run_claims` before the replan and not after |
| A pause in the middle, then `unlit resume`, with a card under a reopened story | the resume ends `done` and the card is `done` |
| The first version's behaviours together (cancel in hand, rename, add, two lanes) | `done`; six cards launched; the report has no `resumed` |

`uv run pytest -q -n 4` on that worktree: **16907 passed, 1 failed in 211 s**: the 11 new tests and the same 16 896
existing ones; the one failure is the guard test (missing unit tests, and one `pass-through` finding for a method
that only forwarded `ref_exists`, which is why 6.2 gives `StoryCensusService` a method that does the lookups). So the
rules of D5 and D11 in every `unlit resume`, the swap and the tree node change no existing test.

(The second version also tried a re-merge of the first tip into an existing merged base, and parking; both are cut
in this version, section 16.)

### 10.3 The second review's faults, and the simpler shape

A third worktree of `df2f3caf`: the second version rebuilt, then changed to the shape of the third version (no parking, no
skip, no pinned branches; D11 by short id; D12; the claims of taken cards kept; rows merged over the rounds; a merged
base only before a story's first card). Twenty scenario tests, the board changed by the real CLI and git from inside
a card's phase, a held card played by a lease row and a claim row of another run with a live pid:

| Scenario | Output |
|---|---|
| N1 (a): `a2` in hand, `a3` and `a4` added, `a3` built on `main` and set `done` | `'escalated': True, 'phase': 'replan'`, detail `stack: branch ... of done card ..., which this run did not build, does not hold ..., the card before it`; launched `a1`, `a2` only |
| N1 (b): `a2` set `done` with a branch under another prefix | refused: `its branch m3/task-a2-... does not exist; cancel the card to leave it out of the stack`; launched `a1` only |
| N1 (c): `a3` added, set `done`, `a4` after it | refused the same way; `a4` not launched |
| N1, the good case: a card finished by hand on its own branch, cut from the card before | `done`; the next card's base is that branch |
| A middle card set `done` by hand, then canceled and the next card re-chained during the wait | one notice `board_change_refused` with the text above, then `board_replan`; `done`; launched `a1`, `a3` |
| A last card set `done` by hand | refused: `does not exist`, `cancel the card` |
| N2 and N3: a held card never freed | `escalated`, detail `ClaimedError: card ... is being driven by run other-run ...` |
| N2: a cancel while the run waits on a held card | `'canceled': True`, with its report |
| N3: a story blocked by an open card of another milestone nobody runs | `escalated` after 29 pauses, detail `StoryBlockedError: story ... is blocked by ...` |
| A held card freed after two reads, with another card canceled in the same edit | nothing launched while it is held; pauses `[60.0, 60.0]`; then the held card's key is this run's, the canceled card's key is gone, the key of the built `a1` is still there; `done` |
| N4: a card an earlier run finished, renamed, with a built card after it | planned; the next card's base is the built card's branch |
| N4: a run whose rows show `a3` built on `a1` around a canceled `a2` | planned; the story is `a1`, `a3`, `a4`; `a4` on `a3` |
| The earlier ones again: the three of B1; the swap of B4 and its resume; add, cancel in hand, rename and two lanes together; insert and cancel before start; unsound then fixed; never fixed, resume refused, fixed, resume `done`; pause and cancel during the wait | all as before |

**20 passed in 6.7 s.** `uv run pytest -q -n 4` on that worktree: **16916 passed, 1 failed in 173 s**: the 20 new
tests and the same 16 896 existing ones; the one failure is the guard test (missing unit tests). So D11, D12 with its
git lookups, the reopened story, the base built only before a first card, the swap and the tree node, all in every
`unlit resume`, change no existing test.

### 10.4 The last review: the third version's faults, and the seven changes

The reviewer's own worktree of `df2f3caf`: the third version rebuilt (the claim swap a direct change of the `run_claims`
rows, not the use case of D8), its faults run, then the seven changes of section 17 built and the scenarios run again.
The board was changed by the real CLI, the branches are real git, `--card` runs are real card runs.

| Change | On the third version | With the change |
|---|---|---|
| 1. The refusal of a held card without its age | a held card, the clock moved between reads: 200 reads, 200 notices, no end | one notice, `escalated` after 29 pauses, `card <id> is being driven by run other-run; ...` |
| 1. A git error in the lookups | not in the list of refused reads | one `board_change_refused` with `WorkflowStepError: ...`, then the next read |
| 2. Every card another run built is looked up | `a3` built on `main` and `a4` on `a3` by `--card` runs: `done`, `a1` and `a2` not in the integration | refused: `... does not hold m3/task-a2-..., the branch of the card before it; merge ... into ..., or cancel card ...` |
| 2. Resumes with no edit during the run, `a1` finished by an earlier run and its branch then deleted, kept only on `origin`, or its card renamed | refused, all three (each ends `done` on `dev`) | `done`, all three |
| 2. A landed story with no branches, its cards `done` or `merged` | refused at once | the other stories are built, then Integrate escalates on the missing tip, as on `dev` |
| 2. The cases of section 10.3: built on `main`, under another prefix, set `done` with nothing built (middle, last, and added as the last) | refused | refused; the last card, canceled during the wait, lets the run end `done` |
| 2. The parked card fixed by hand on its branch; `merged` cards with their branches | `done` | `done` |
| 3. A card added and finished between two picks | `a3` built by a `--card` run on `a2`: no replan, `done`, `a3` not in the integration | one replan, `done`, `a3` in the integration |
| 4. A built card set back to `todo` | `a1` built again after `a2`: `done`, the new commits not in the integration | refused: `card <a1> is open and stands before card <a2>, which this run already built; ...`; `a1` launched once |
| 5. A built card moved to another milestone, with a card added after `a1` | `done`, `a2`'s commits not in the integration | refused: `... is now under another milestone; ...` |
| 6. The `done` mark of `a1` missed twice, with a card added | `a1` launched twice | `a1` launched once, the mark written at the lane's end; in a resume too, with the one plan to the same plan of section 4 |
| 7. The slot wait | text only | text only: the reviewer's first round showed a replan that waited while another milestone's lanes held the slots |

Two real engines in one process, two milestones of three open cards each, with the seven changes: one card moved from
one to the other is
built once, both `done`, one pause; a swap of two cards ends both `escalated`, 29 pauses each, nothing built twice; a card
moved while the first run built it stays in that run's stack (`done`), and the receiver is refused with `its branch
... does
not exist`. On the third version, a
milestone and a story that wait on each other in a board run: 29 pauses, then the board run returns.

With the seven changes, `uv run pytest -q -n 8 tests/modules/runs tests/acceptance`: **4357 passed**. The rest of the
suite
was not run on it.

`unlit plan check` on a scratch proposal of the plan's tasks, with their files, sizes, requirement ids and edges:
`"findings": []`, 30 tasks, 6 150 lines, a critical path of 20 cards, 3 lanes. The proposal is not committed.

**Read, not run,** in any of the four: every comment and its text; the story rows of `R-REPORT` at each end; a kill in the
middle of `record_plan`; the resumes after a mutual swap; an earlier run's card canceled or archived in the middle of
a run (section 9); the seven changes over the real `SwapClaims`; two processes; a
detached run; a real 60 s wait; `xarch review`; anything on the tree after 9.1. `settle` and the checkpoint filter were
built by the reviewer in the second round: `settle` was run (after an escalation the other stories finished), the filter
was not shown to stop a replay.

## 11. What this milestone relies on from roadmap 9.1

To be read again when 9.1 is on `dev`.

| File after 9.1 | What is relied on, or done to it |
|---|---|
| `unlit/modules/runs/adapters/workflow_runs_board.py` | `RunsBoard.tree`, `show`, `roots` and `comment_add` answer and raise as `BoardModuleRunsBoard` does today; a `BoardError` keeps its `error_type`. The watch adds one `tree` call per card start; every call passes `repo_dir` (9.1 refuses `None`). No new board method: no seventh use case in `workflow` |
| `unlit/modules/runs/adapters/workflow_controller_steps.py` | `set_card_status`, `ref_exists` and `run_git`, unchanged |
| `unlit/modules/runs/adapters/runstore_run_records.py` | **edited** by task S3 (`reclaim`); its unit test `tests/modules/runs/adapters/test_runstore_run_records.py`, which 9.1 writes, gains rows for the new result |
| `unlit/modules/runstore/adapters/db_run_holds.py`, `db_run_store.py`, `db_leases.py`, `live_control.py` | **edited** by task S1; 9.1's task 1.4 changes only the import of the record classes in the first two |
| `unlit/modules/runstore/contract/`, `application/controller.py`, `services/hold_service.py`, `ports/run_holds.py` | **edited** by task S2: one command, one result union, one method each |
| `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/run_config.py`, `run_tree.py` | **not edited**: this design adds no recorded field, so the twin and its schema test are not touched |
| `unlit/modules/runs/application/ports/milestone_statuses.py`, `adapters/board_runstore_milestone_statuses.py` | not touched |
| `unlit/bootstrap/app.py`, `_runs` | edited by task C9 only: `MilestonePreflightService` is built before the engine and a `ReplanService` is handed to it. This adds no rule to `_runs` |
| `tests/modules/runs/application/wired.py` | edited by tasks B2, C3, C6 and C9; 9.1's task 5.1 edits `resumes()` and `flags()` in the same file, not `engine()` |
| `docs/project/adrs/0001-...` | exists, so this milestone's ADR is `0002` |

## 12. What changed against the old section 8, and why

| Old section 8 | Now | Why |
|---|---|---|
| The run ends `stopped` with `"control": "replan"`; the board loop resumes it (B5, B6) | The engine loops inside one hold | D1 |
| Only `unlit run --board` is live (`live=False` default) | Every milestone run | D6 |
| A fingerprint per card (title, description, status class, parent, edges), with rules for the run's own writes | Pending work: ids and edges of cards not taken, each with whether it is finished | D2 |
| Notice `board_text_changed` for a card not started | Cut | The lane reads the text when it starts the card; milestone 1 already drops a stale plan and checkpoint with a notice |
| A change the preflight refuses is "ignored": the run goes on with its plan | The run starts nothing and waits, then escalates | D4; going on would build a canceled card |
| `MAX_IDLE_REPLANS` (3), entry `stopped` | Cut | No resume, so no resume loop (6.3) |
| The watch checks soundness at every lane pick | The lane pick only compares; soundness is checked once, by the engine, when the lanes have returned | A lane cannot act on a refusal, and the board may change again before the lanes return |
| "The story is rolled up again before the resume plans" | A read rule that needs no row, and one write of `in_progress` on the story when the plan is accepted | D5 rule 3 |
| Recorded branch and base for every finished or started subtask | The recorded branch for finished subtasks; bases follow through `subtask_branch` | D5 |
| `board_ongoing_edit` at the first pick that sees the edit | `card_edited_while_running` when the card ends | D7 |
| A story canceled while its card runs: comment on the card and on the story | On the card | The lane is at the card; the story's status already says `canceled` |
| An unstarted card before finished work: "ignored and flagged" | Refused, with every other way built work could move (`R-BUILT`, D11), by the replan and by `unlit resume` | Going on loses finished work with the run `done` |
| Claims not mentioned | Swapped at every replan; a held card is a refusal (D8, D9) | Two runs could build one card |
| A deviations section and test-map rows per task (F2, and every card) | None | `engine-deviations.md`, `engine-test-map/`, `board-contract.md` and the parity axis are gone from `dev` |
| Pick 3 "to be confirmed" | The 60 s pause is used for the wait on an unsound board; no timer while cards run | Confirmed by the owner; a change can be acted on only when a card ends, so an earlier read buys nothing |
| 9 tasks (B1 to B6, C1, C2, F2), sizes "estimates", `bootstrap/app.py` in three of them | 30 tasks of 270 lines or fewer, `bootstrap/app.py` in one; `unlit plan check` reports no finding on the cut | `unlit plan check` rule SIZE; milestone 1's wiring cards ran long; the claim swap and the reviews' fixes |

## 13. Open questions, and the answer assumed

Decided and no longer open: a replan swaps the claims for real (D8); after an escalation the healthy stories finish
on their plan (D10); nothing is parked (D9, by the bar the coordinator set). The first four below are the owner's to
decide. The rest are stated so that a reviewer can disagree.

1. **(owner) How long does a run wait for a board it cannot plan?** Assumed: 30 reads, 60 s apart, counted again when
   the refusal changes (a held card's heartbeat age is no change), then `escalated`, for every kind of refusal.
2. **(owner) Does `unlit run --milestone` on its own get the feature?** Assumed: yes, the same as inside a board run.
3. **(owner) May setting a card or a story `done` by hand stop working as "skip it"?** Assumed: yes. A card set
   `done` with nothing built is refused with "cancel it instead" (D12); a story set `done` with open cards is opened
   again (D5 rule 3). Today a resume skips both, and breaks on the missing branch or tip.
4. **(owner) Is it enough that a replan shows as a `warning` event, with no comment on the milestone card?** Assumed:
   yes. A refusal is commented, because a person has to act on it.
5. **May a card another run holds stop the whole run, not only its story?** Assumed: yes (D9).
6. **A finished card set back to `todo`: built again at the next plan?** Assumed: yes when no built card comes after it,
   as a resume does today; refused when one does (D11), because its new commits would be in no integrated branch.
7. **Does a story run get any of this?** Assumed: no. Its lane already reads each card when it starts it.
8. **Is 0002 the ADR's number?** Assumed: yes, after 9.1's 0001.

## 14. Out of scope

Pausing or restarting a card in hand. Renaming the branch of a card that has not started. Moving built work (refused,
D11). Skipping a card or a story by setting it `done` (D12, D5). Acting on a new edge onto a story that already
started. Going on with the other stories while a card is held by another run (D9). Building a merged base again when
a blocker's tip moved. Ending a slot wait for a replan. A file or database watch. Live story and card runs. A change
after Integrate started. Dropping the work of a canceled card from the stack by the run itself. Release, tag, version
bump, reinstall.

## 15. The review of the first version, finding by finding

Each finding was checked here before it was acted on. None was refuted. This table is the second version's answer;
where a row names something the third version cut (the skip of `R-SKIP`, parking, `R-SLOTS`, `R-BASE`, `pinned`, the
`story_root_kept` notice), section 16 says what replaced it, and section 17 what changed last. "Reproduced" means
section 10.2 shows the
fault on the first version and its end on the revised rules.

| Finding | Verdict | What was done |
|---|---|---|
| B1: a card under a closed story is announced and never built (three ways) | Reproduced, all three | D5 rule 3 needs no row; the story is written `in_progress` when the plan is accepted; `added` is taken from the plans (6.1 `plan_changes`) |
| B2: a card or story closed by hand breaks the stack | Reproduced for a card (middle and last) | D5 rule 4 (`R-SKIP`): skipped for bases and tips, kept for the shape check. A story closed by hand is not supported: `R-CANCEL` names cards and canceled stories only, and the story is opened again (stated in section 1) |
| B3: a card moved between two running milestones ends the receiver `escalated` | Read in the code: `ClaimedError` was one of the capped refusals | D8, the swap for real: three cards, within the budget given, so the cheap guard is not taken. D9, parking. *Tried* |
| B4: built work can leave the stack, run `done` | Reproduced | D11, which replaces `behind_built_work` and `R-BEHIND` |
| B5: the advised `unlit resume` loses the work | Reproduced: the first version's resume planned the board | D3, D11: the check is in the preflight; the resume raises the same text. *Tried* |
| I1: a lane waiting for a slot holds up the replan | Read in the code: `_slotted` asks the watch only once it runs | `R-SLOTS`: the slot wait registers with the watch |
| I2: after an escalation any edit stops the other stories | Read in the code: the asking was sticky whatever the lanes' state | D10, `R-ESCALATED` |
| I3: an edge onto a started story is ignored; a merged base is not cut again | Read in the code (`BasesService.build` merges `tips[1:]`) | `R-BASE`, *tried* with its condition; the edge is warned (`story_root_kept`) and documented, not acted on |
| I4: checkpoints of the recorded stage are replayed | Read in the code: every round got the same mapping | 6.2, step 1 of the loop |
| I5: the "cancel the cards after it" recipe cannot work | True: a kept card stays a link, so canceling later cards changes nothing | the comment advises the revert, or a new run |
| I6: branches built by an earlier run are forgotten | True: only this run's rows were pinned | D5 rule 2, `pinned` |
| I7: the reports miscount, and yielded stories stay `started` | Read in the code | `completed` in the refused report, `run_total`, `stopped` story rows at the end |
| Minor: the replan comment's key | True: the outbox drops a key it posted | keyed by the lease token |
| Minor: a `BoardError` at the pick before Integrate | True: it would have ended the run with no final row | a refused read |
| Minor: the node of `roots()` | True: read a moment before the tree | `milestone_card` is the tree's node |
| Minor: an earlier `pending` outcome whose story is gone | True | `carried_outcomes` drops it |
| Minor: README lines 729 to 730 | True: "a story added after the milestone run started ... can run beside it" | rewritten by the docs task |
| Waiting: count again on a new text; no limit for what clears by itself | Agreed | D4, D9 |
| Plan: split C5; E1 tests only; six more tests over real code | Agreed | the engine is three tasks (C7 to C9); story E holds no production file; the six tests are tasks E2 and E3 |


## 16. The second review, and what was cut

The reviewer checked the second version (commit `69fbd0c0`): the architecture and the claim swap hold; six findings
and a request to simplify. Each finding was reproduced or read in the code; none is refuted. This table is the third
version's answer; section 17 changes D11, D12 and the wait again.

| Finding | Verdict | What was done |
|---|---|---|
| N1: a finished card this run did not build is trusted as a link, or skipped silently | True in all three forms; the skip rule looked only at cards with a `pending` row | D12: one check with two outcomes, link or refuse. *Tried*, (a), (b), (c) and the good case |
| N2: a cancel while a story is parked crashes on a missing row | True: the last plan had no rows for a parked story | Parking is cut, so no plan lacks a story's rows for that reason; the rows of earlier rounds are kept under the new ones all the same. *Tried:* a cancel while the run waits on a held card ends `canceled` with its report |
| N3: a parked story can make a run wait for ever | True for both ways | No wait is without limit any more (D4, D9). *Tried* for the outside card nobody runs; the mutual case is reasoned in 6.3, not run |
| N4: the built-work check refuses legitimate resumes | True for both | D11 compares by the short id at the end of the recorded base; D5 rule 1 does not keep a canceled card another built card was built around. *Tried*, both |
| N5: a lane the watch woke can drive a card on the event loop | True | The slot wait is not touched any more, so the watch wakes no lane |
| N6: a merged base is built again for a story that already started | True | The lane builds a base only before the story's first card. In the prototype; the whole suite passes |
| Minor: finished cards lose their claim at a swap | True | the swap's keys hold every taken card. *Tried* |
| Minor: ids with a `done` row in `never` | Moot | `never` is cut with the skip |
| Minor: a `done` run must record a story `done` when its last open card was canceled | True | story rows written at every end (6.2) |
| Minor: narrow `R-REPORT` | Agreed | section 2 |
| Plan: split B2 and C4; watch C5; drop `kept_roots`; merge E1 into C10; one test over real code for each of N1 to N4 | Agreed | the watch is two tasks, the replan service three, none over 260; `kept_roots` and its notice are gone; the whole-run tests D2 does not repeat sit with the wiring task; the N tests are named in the plan |

**What was cut, and what the user then sees.** Each was weighed against the bar: no silent loss of work, no hang, no
double build.

| Cut | It was for | Instead | What the user sees |
|---|---|---|---|
| Parking a held card's story (second version's D9), its `parked` argument, notice and comment, and the wait without limit | going on with the other stories while one card is held | a refusal like any other (D9) | the whole run starts nothing while the card is held; after 30 minutes `escalated`, naming the card and the run that holds it; `unlit resume` when it is free |
| Skipping a card set `done` by hand (`R-SKIP`) | "set done" as a way to skip a card | D12 refuses | the run waits and says to cancel the card; canceling a middle card needs the next one re-chained, as today |
| Pinning the branch of a card an earlier run finished (`pinned`) | renaming such a card in the middle of a run | D12 refuses when a card would stack on it | the comment names the branch that does not exist; rename the card back. When the next card is finished too, nothing is refused |
| Ending a slot wait when a replan is asked (`R-SLOTS`), and with it N5 | a replan that waits for a lane that waits for a slot | nothing | In a board run another milestone's lanes may take the slots first, so the replan can be late by one of their stories. Nothing is lost |
| Merging the first tip again into an existing merged base (`R-BASE`) | a blocker story that got a card after the base was built and before the story started | nothing | the story's cards do not see that card's work; Integrate merges it, as it merges every story's tip |
| `kept_roots` and the notice `story_root_kept` | telling that an edge onto a started story is not acted on | a README line | nothing in the event stream |
| The comment on the milestone card for each replan | a sign on the board that a change was taken | the `board_replan` warning event | `unlit watch` and `unlit events` show it; the board shows the new card `in_progress` when its turn comes |

Kept although rare, because cutting it would lose work or build a canceled card: the kept canceled card (behaviour
4), the reopened story (a card added under a finished story is an ordinary "add"), the claim swap (double build),
`settle` after an escalation (the owner's decision; it needs the check that a canceled card is not built), the
checkpoint filter (a stale checkpoint would be continued), the story rows at a run's end.

**The edits that are refused**, each by the one wait of D4 and with a text that names the card: built work moved
or set back to `todo` under built cards (D11); a `done` card that is no real link (D12); a card another run holds, and
a story blocked from outside (D9); a
board of a shape no run can plan. **Not refused and not acted on:** a new edge onto a story that already started; a
story set `done` by hand (opened again).

## 17. The last review: seven changes of rule

The reviewer checked the third version (commit `e2a677e8`) for silent loss, hangs, double builds and false refusals, and
wrote these changes. All were accepted. Section 10.4 gives the output for each.

| # | Rule | Where | Standing |
|---|---|---|---|
| 1 | A held card's refusal is compared, recorded and commented without the holder's pid and heartbeat age; a git error of the lookups is a refused read | D4, `R-WAIT`, 6.1 `refusal_text`, 6.2 | proved: the wait ends, one notice; the git error is read again |
| 2 | Every finished card this run did not build is looked up; the branch may be on `origin`; the card before is the nearest one with a branch; a missing branch is refused only under an unbuilt card or at the end of a story the run has a row for | D12, `R-LINK` | proved: the chain of two, three resumes `dev` accepts, the landed story, the refusals of the second review |
| 3 | A card added and already finished is drift | section 4, `R-ADD`, 6.1 `drifted` | proved for a `--card` run's card |
| 4 | An open card before built work is refused, a built card set back to `todo` included | D11, `R-BUILT`, section 9 | proved for the card set back; the new card put before a built one was proved before, by its base |
| 5 | A built card under another milestone is refused | D11, `R-BUILT` | proved |
| 6 | A built card the board shows `in_progress` is planned as `done` | D5 rule 1, `R-ONCE` | proved in a replan and in a resume |
| 7 | The slot wait can make a replan late by another milestone's story | 6.3, section 16 | text only |

Two things the changes leave as they are, on purpose: the two resumes named at the end of D12 stay refused, and a run
resumed after a missed mark plans once more to the same plan (section 4).
