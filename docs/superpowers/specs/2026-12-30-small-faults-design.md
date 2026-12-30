# Five small faults: design

Date: 2026-12-30. Status: design, second draft after one independent review, not built. Written on `dev` `ee5f83ba`.
Plan: `docs/superpowers/plans/2026-12-30-small-faults.md`.
Source: the brief `~/.claude/afk/small-faults/brief.md` and its probes, and
`~/.claude/afk/live-board-3/landing/sql-client-later.md` for fault 4.

Five faults found while the live board landed. Each story stands alone: any of them can be left out, and none needs
another. Every fix is a refusal with a clear text, or one more pass of code that exists. There is no new command,
option, event kind or exit code, and nothing stored changes shape.

Built after the slot line (milestone `ca745332`) has landed on `dev`. No card here edits a file the slot line's
plan changes, the README aside (fault 5 adds one sentence to "Resources").

## A. What this design stands on

- **Run here:** the brief's probes `test_p1` and `test_p1b` (both end `escalated` with `only 3 of 5 commits on ...
  carry their Plan-Hash trailer`), and two more written for the first draft and deleted after one run: a card that
  is not first fails the same way; a rebuilt card whose blocker story gained a card is built without a fault.
- **Read from `runs.db` with `mode=ro`:** no phase of 105 runs carries the text `carry their Plan-Hash`; all queued
  comments are `posted`; the replays and the read times of section 7.
- **Proven by the review of the first draft** (the reviewer ran it; not run again here): everything section 6.2
  says SQLite does; the two boards of 3.1 marked "review"; the end pass that wrote over another run's card (5.1);
  the three rows of `test_built_work.py` and the two engine tests named in 3.7 and 5.5.
- Everything else is from reading the code.

## B. Scope decisions

Made by the session that shepherds this work, after the review; they are not the owner's.

- Comments lost before they are queued (the brief's 2b) get no card. It stays a known limit, as the README has it.
- Side files replaced while a connection opens (item 2 of the SQL client's list) gets no card.
- The fork guard of the SQL client stays and stands alone.
- The reopening of the SQL client is designed again (6.2) as its own last story, which can be left out.
- Each story's README change is part of its code card.

## C. Where the code says otherwise than the brief

| Brief | Code | Consequence |
|---|---|---|
| Fault 1, cause: `_begun` judges no card that is the first of its story. | Not the whole cause. A built card that is open again is judged by `_judged`, which passes a first card too; a card that is not first passes `_holds` when its branch holds more than the card now before it; and a card passes when the card now before it was built elsewhere than the plan says (3.1, ways c and g). | The rule is about every card to be built again, and reads the recorded base of every card on the way (3.2). |
| Fault 1, idea: refuse when the recorded base is not the base the plan gives. | That refuses boards that work today (3.1, d to h). | Refuse only when the plan's base does not hold the recorded one, by names and then by git (3.2). |
| Fault 1, idea: the advice `cancel card X and add it again`. | A canceled card whose row is `done` keeps its work in the stack (README, "Cancel a built card"). | Two texts (3.4). |
| Fault 2b: the walk writes the row `done` in `step_runner`. | It is `step_runner.record_status`, called by `workflow/adapters/pygents_engine.py:112`. | None; 2b has no card. |
| Fault 3: repair once more. | `MarkRepairService.repair` writes `done` over `todo` too, and over the card of any `done` row, whoever builds it now. | A method that writes over `in_progress` only, for the cards this process completed (5.2). |
| Fault 3, "`show` cannot tell a person's `todo`" (first draft). | Wrong: the board's tree carries `written_at`, and `recorded_work._unmarked` uses it at a resume. | 5.4 gives the real reason. |
| Fault 4: `runs.db` has its own code and its own fork hook. | Every **write** to `runs.db` goes through a `SqliteClient` (`bootstrap/app.py:496`; the writer thread of `DbRunStore` runs its jobs on it). `DbRunStore` also keeps one read-only connection of its own (`_open_reader`, `db_run_store.py` about line 910). | `runs.db` has every weak spot of the client, and one more that the client cannot reach (6.4). |
| Fault 4, item 1: each thread closes its own connection, by a generation number. | Proven wrong by the review: a new connection opened while another thread's stale one is open loses committed rows. | All connections close together, when no thread is inside a block (6.2). |
| Fault 4: `close_every_connection()` must refuse with another live thread. | An existing test pins that it closes a live thread's connection. | It stays; the fork gets `close_for_fork()` (6.3). |
| Fault 5: the newest 300 at the 90th percentile. | It falls after 32 more slow suites: hours. `test_runstore_step_costs.py` pins the read of 50. | The 95th percentile of the newest 500, through a second port method (7.2). |

Sections 3 to 7 are the faults: 3 is fault 1, 4 is fault 2, 5 is fault 3, 6 is fault 4, 7 is fault 5.

## 3. Fault 1: a card built again on a branch that holds foreign work

### 3.1 What happens today

A card the run built or started has a branch. When the board changes so that the card is built again from another
base, the branch is checked out as it is (`WorktreeService.ensure`), and the review counts the commits between the
new base and the branch. Commits of other cards that the old base held are counted and do not carry the card's
Plan-Hash: the review blocks, the run ends `escalated`, and a resume does the same.

Ways in:

| # | Board change while another story runs | Built again | New base | Branch was cut from | Shown by |
|---|---|---|---|---|---|
| a | `a1` deleted, `a2` set `todo` | `a2`, first | `main` | `a1`'s branch | brief |
| b | `b1` set `todo`, story B unblocked from A | `b1`, first | `main` | A's tip | brief |
| c | `a2` deleted, `a3` set `todo` and blocked by `a1` | `a3`, not first | `a1`'s branch | `a2`'s branch | probe here |
| g | `b1` was built on `main`, `c1` on A's tip; then B is blocked by A, C by B only, `c1` set `todo` | `c1`, first | `b1`'s branch, which was cut from `main` | A's tip | review |

Boards that work today and must go on working:

| # | Board change | Built again | New base | Branch was cut from | Shown by |
|---|---|---|---|---|---|
| d | `b1` set `todo`, `a3` added at the end of blocker story A | `b1` | `a3`'s branch | `a2`'s branch, which `a3` will be cut from | probe here |
| e | started story B gets a `blocked_by` edge onto A | B's first card | A's tip | `main` | README |
| f | story B gets a second blocker | B's first card | `base-<B>` | A's tip | reading |
| h | paused while `b1` is in hand; A's branch merged into `main` with a merge commit; A archived; resumed | `b1` | `main`, which now holds A's tip | A's tip | review |

The row of a card that is planned again is written with the new base (`PlanRecordService.record_plan`). After the
fault the row of `a2` says `main`: the record no longer shows it.

### 3.2 Behaviour wanted

- **F1.1** A plan is refused when it would build a card on a base that does not hold the base the card's branch was
  cut from. "A card" is a subtask of the plan that is open (neither finished nor out of play), is not in play
  outside the milestone, and whose row in the run `has_begun` (a `done` row included), under any story row but
  `integrate`. Its **recorded base** is its row's `base_branch`; its **plan's base** is what `stack_bases` gives it.
- **F1.2 By names first, with no git.** The plan's base holds the recorded base when the recorded base is the run's
  base branch, or is the plan's base, or is among the branches the plan's base stands on. What a branch stands on is
  read downwards, one step at a time:
  - the branch of a card whose row `has_begun`: that row's **recorded** base, never the plan's;
  - the branch of a card of the plan with no such row: the base the plan gives it (it will be cut from there);
  - the merged base of a story of the plan whose root is `merged`: the run's base branch and the tip of each of its
    blockers;
  - any other branch: nothing.
  Branches are matched as the existing rules match them, by their last 8 characters: a card's short id, or a
  story's for a merged base.
- **F1.3 Then by git, for the cards names did not clear.** Outside the pure logic, with read-only git:
  - a card whose own branch does not exist, locally or on `origin`, is cleared: there is nothing to count;
  - a card is cleared when its recorded base is an ancestor of its plan's base (`merge-base --is-ancestor`), the
    plan's base read as the card's worktree measures it (`origin/<base>` when that resolves, else `<base>`), the
    recorded base by its local branch, else its `origin` ref;
  - a check git cannot answer (a ref that does not exist, such as a plan's base that is not built yet) does not
    clear the card.
- **F1.4** Each card left is one text of 3.4. The refusal is `CardShapeError` whose text is `built work: ` and the
  texts joined by `; `, so it reaches a live run as `board_change_refused` and the comment on the milestone card,
  and `unlit resume` as its refusal, with the same words.
- **F1.5** The rule is judged only when `built_work_problems` names nothing: its texts come first and alone, and
  `built_work_problems` itself does not change.
- **F1.6** A refused plan records nothing, so the row keeps its base, and every later look answers the same text.
- **F1.7** Boards d, e, f and h are planned and built as today.

How each row of 3.1 is decided: a, b, c: names fail, git fails, refused. g: the walk from `b1`'s branch reads
`b1`'s recorded base `main`, so A's tip is not found; git says A's tip is no ancestor of `b1`'s branch; refused.
d: `a3` has no row, so its base is the plan's, `a2`'s branch: cleared by names. e: the recorded base is the run's
base branch: cleared. f: the merged base stands on A's tip: cleared. h: names fail (`main` stands on nothing), git
says A's tip is an ancestor of `main`: cleared.

### 3.3 Decision

**The plan is refused; nothing is repaired.** Rejected:

- *Build the card from the recorded base*: the stack would differ from the board without a word.
- *Reset the branch to the new base*: it throws away work a card of another story may stand on.
- *Compare the two bases for equality* (the brief): refuses boards d to h.
- *Names alone* (the first draft): refuses board h, an ordinary thing to do.
- *Git alone*: it cannot answer for a base that is not built yet (board d).
- *The rule inside `built_work_problems`* (the first draft): three existing rows of `test_built_work.py` would
  change their expected answer (3.7). As a step of its own after it, none does.

What the rule can and cannot promise. It reads names and refs as they are when the plan is made. It is known to be
wrong in one direction only, towards refusing (3.6). It was not proven that no failing board passes: a card
finished outside the run has no row, so the walk takes the plan's word for where it stands, and a branch moved by
hand after it was cut is read as it is now. A board that passes and still fails ends as today: the review blocks.

### 3.4 The texts

For a card whose row is `done` (built, and open again):

```
card <id>, which this run already built on branch <branch>, is open again; its branch was cut from <recorded base>
and the board now puts it on <plan's base>, which does not hold <recorded base>; set it done again to keep its work
and add a new card after it for the change, or put the cards and blockers before it back as they were
```

For a card whose row is not `done` (started, stopped or escalated):

```
card <id>, which this run already started on branch <branch>, was cut from <recorded base> and the board now puts
it on <plan's base>, which does not hold <recorded base>; put the cards and blockers before it back as they were, or
cancel card <id> and add it again
```

Each is one line in the code. `<id>` is the full card id; the branches are printed as recorded and as planned. The
second ends with the advice rules 6 and 7 give. The first offers no cancel: a canceled built card keeps its work in
the stack.

### 3.5 A run that is already in this state

A run that escalated at the review before this fix has the wrong base in its row. The rule sees nothing by names;
`unlit resume` plans, drives the card and ends `escalated` again with the Plan-Hash text. Not fixed in code. The
README gets a row for that text (3.7). No run in the store is in this state (section A). After the fix no run gets
into it: the plan is refused before anything is recorded.

### 3.6 Edge cases

- **The recorded base's branch was deleted** (for example A's branches removed after the merge of board h): git
  cannot answer, the plan is refused although it would work. The text's ways out work. `unlit` keeps a worktree on
  each branch it built, so such a branch is not deleted by accident.
- **The recorded base moved on after the card was cut** (a card under it was built again and gained commits): its
  tip is then no ancestor of the plan's base even where the cut was. Refused although it would work.
- **A legitimate move, then a move back.** Board d is accepted and the row of `b1` then says `a3`. If `a3` is
  deleted afterwards and `b1` set `todo` again, names fail; git clears it only when `a3`'s branch still exists and
  the plan's base holds it. Else refused although the branch was cut from `a2`.
- **A card with an edited text.** `docs_commit` raises `SharedStaleBranchError` today; the plan is now refused
  first. That error stays for a story run.
- **A resumed story run** makes no built-work check, today and after.
- **A card finished on the board** is never judged: nothing is built, so nothing is counted.
- **A merged base whose blocker was removed** still holds that blocker's work (a merged base only grows). The names
  match, the card is built without a fault, the removed blocker's work stays: as today.
- **Cost.** No git for a board with no such card. Per card names do not clear: two or three ref look-ups and one
  ancestry check.

### 3.7 Existing tests, and README rows

No existing test changes its expected answer, because `built_work_problems` is not changed. With the rule inside
it, the review found three rows of `test_built_work_problems_names_built_cards_the_plan_would_lose` that would:

| Row | Pins today | Board | After this design |
|---|---|---|---|
| `a_started_card_that_is_now_the_first` | `[]` | card 12, started on card 11's branch, is the only card left of its story | The row still passes. **The board is refused one step later**, by F1.3, unless git finds card 11's branch in the run's base: it is way a with a started card. |
| `the_card_another_one_stands_on_stays` | the side-by-side text | card 21 of story 2 was started on card 14's branch and story 2 has no blocker | The row still passes, and by F1.5 the preflight answers that text alone. When the side-by-side fault is mended, card 21 is judged. |
| `a_moved_built_card_another_one_stands_on` | the "is now under story" text | card 13, started on card 12's branch, is now first of its story | As the row above. |

That the board of the first row is refused where it was accepted is the point of the fix, and a question for the
owner all the same (section 10).

README:

- "A running milestone follows its board", row *Delete a built card*: add "A built or started card after it that
  is built again is **refused**: its branch holds the deleted card's work."
- Same table, row *Set a built card back to `todo`*: "... the card is built again when no built or started card
  stands after it **and what it now stands on holds what its branch was cut from**, else the plan is **refused**."
- "Changing the board of a paused run", row *Set a built card back to `todo`*: the same condition.
- The table of refusals there: one row per text of 3.4. For the second: "Cancel X and add it again as a new card.
  X's work is left out, except what another story was already built on: that story keeps X's commits."
- One more row, for `only N of M commits on B carry their Plan-Hash trailer` on a card that was built or started
  before: "an older `unlit` built the card again on a branch that holds another card's work. Cancel the card and
  add it again, then resume; a story already built on the canceled card keeps the older commits."

## 4. Fault 2: comments queued for a card that left the plan

### 4.1 What happens today

A resume flushes the pending comments of the cards of its plan (`milestone_card_ids`). A story canceled while its
card was in hand is not in the plan, so a comment queued for that card before a kill stays `pending` for ever, and
the run ends `done` (the brief's probe `p2`).

### 4.2 Behaviour wanted

- **F2.1** The start flush of a resumed milestone run or story run also covers the cards of the run's own rows:
  each story row's card and each subtask row's card, but those of `integrate` and `bases`, whatever the plan holds.
  It stays **one** flush, so one failed post is counted once.
- **F2.2** A fresh run flushes as today.
- **F2.3** A comment queued for a card that was deleted since fails at most three flushes, one per resume, each a
  warning, and is then `abandoned`: the outbox's existing limit. It is no longer silently `pending`, and it makes
  no noise for ever.

Decision: one flush over a wider list. Rejected: a second flush by run id (one board failure would count twice, and
three counts abandon a comment); flushing by run id alone (the start flush would stop posting an earlier run's
comments on the plan's cards).

### 4.3 The known limit that stays

The walk records a card `done` before the lane composes and queues its comments. A run killed between the two
leaves a `done` card with no comment, and the resume does not build the card again. Not fixed: all 1,448 comments
queued in the store are `posted`, and the README says it ("A run killed in the instant after a card ended can lose
the card's comments"). A fix would queue a short done comment at the resume for a `done` row whose key is not in
the outbox; the review comments of that instant could not be written again in any case.

### 4.4 README

One sentence under "What shows": a resume posts the comments its run queued for cards that are no longer in its
plan; a comment for a card deleted since is abandoned after three resumes.

## 5. Fault 3: a mark that stays unwritten after a database lock

### 5.1 What happens today

Another process holds the board's database while a card ends. `mark_done`, the done comment and the lane's repair
fail, each with a warning. The lock goes away. The run ends `done`; the board keeps the card and its story
`in_progress`, and the comment stays `pending` with the words "will retry". A `done` run cannot be resumed, so
nothing retries, and a later run of the milestone reads the card as open.

What the first draft got wrong, proven by the review: a milestone run claims only its remaining cards. An end pass
over every `done` row of the run wrote `done` over a card that an earlier process of the run had built and that
another run was building now.

### 5.2 Behaviour wanted

- **F3.1** At the clean end of a milestone run, before Integrate, and at the clean end of a story run, the run
  writes `done` on each card **this process completed** (the `completed` of its lanes' outcomes) that the board
  shows `in_progress`. Each write is the warning and the notice `mark_repaired` of today: `re-applied the mark
  'done' on <card>: the board said 'in_progress'`.
- **F3.2** A card the board shows in any other status is left as it is. In particular a card a person set back to
  `todo` after its lane ended stays `todo`. A card completed by an earlier process of the run is not looked at.
- **F3.3** Then the run flushes once, over the cards this process completed and no other: not the milestone card,
  not a story card.
- **F3.4** Neither step can fail the run. An `Exception` of one story's marks is the warning the lane gives today:
  `could not repair the marks of story <story id>: <type name>: <message>`, and the next story is still tried. An
  `Exception` of the flush is the warning `could not post the queued comments of the finished cards: <type name>:
  <message>`. A `BaseException` that is not an `Exception` propagates.
- **F3.5** The clean end only, and only when this process completed a card. A run that ends escalated, paused,
  canceled or refused can be resumed, and the resume repairs and flushes.

### 5.3 Decisions

- **`in_progress` only.** The run writes `in_progress` when a card starts, and nothing else of the run leaves a
  built card there. Rejected: the lane's `repair`, which also writes over `todo`.
- **This process's cards only.** They are the cards the run held a claim on until now. Rejected: every `done` row
  (proven wrong, 5.1).
- **Not the milestone card in the flush.** With the start flush and the run-end post, a third try in one run would
  use up the limit of three for a comment on the milestone card.
- **Every `Exception` of the flush is a warning.** The start flush lets one propagate, and at the end that left the
  run row `started` with every card done (proven by the review).
- **A story run too.** Same fault, same missing way back.
- **Before Integrate.** Integrate can take long and can escalate; the marks should be right before it starts.

### 5.4 Edge cases

- **Both marks failed** (`in_progress` at the start and `done` at the end): the card reads `todo` and the end pass
  leaves it. It could be told from a `todo` a person set: the tree carries `written_at`, and `recorded_work` uses
  it at a resume (`unmarked`). The end pass does not, to stay at one `show` per card: it would need a read of the
  tree and the rule of `unmarked` in the mark service. Not fixed; the warnings of both failed marks are in the
  report.
- **The lock is still held at the end.** The marks warn, the flush counts one more failure for each comment: two of
  three in this run. A comment is `abandoned` only when the start flush of a later run fails too.
- **A person sets `todo` between the read and the write of one card.** A few milliseconds; the mark overwrites it.
  The lane's repair has the same window today.
- **A pending comment after a `done` run** is posted by the start flush of the next run of the milestone, as today.
- **Cost.** One `show` per card this process completed, and one query of the outbox.

### 5.5 Existing tests, and README

Two existing tests keep the board's write lock refused to the end of a run that ends `done`, and assert the exact
warnings. The end flush tries their cards' comments a second time, so each gains warnings and nothing else:

| Test | Gains |
|---|---|
| `test_the_warnings_are_one_list_start_flush_lanes_then_comments` (`test_milestone_engine_service.py`) | one: the done comment of `a1`, attempt 2, after the lane's warning for it and before the run-end post's. The milestone card's lines are as they are, because the end flush leaves it out. |
| `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` (`test_milestone_run_service.py`) | three: the done comments of `a1`, `a2` and `b1`, attempt 2 each. The relaunch still posts every row. |

This is not a loosening: each list grows by texts the test's own helper builds, and every other assertion stays.
It is a changed expected answer, so it is a question for the owner (section 10), with the alternative that changes
no test: flush only the cards whose mark the end pass just wrote. That covers the brief's case and leaves a comment
that failed alone `pending`, as today.

README, the paragraph that starts "When the board missed the `done` mark of a built card": add "A run that ends
`done` writes the mark itself before Integrate, for each card it built that the board still shows `in_progress`,
and tries once more to post those cards' comments."

## 6. Fault 4: the SQL client

`unlit/infra/sql/client.py`. One `SqliteClient` serves the board's database (`bootstrap/app.py:278`) and one serves
`runs.db` (`:496`). The items are those of `sql-client-later.md`.

### 6.1 Can a fork meet live threads?

By reading: **no path of `unlit` does today.** `tests/architecture/test_one_fork_site.py` keeps one fork site,
`infra/process_fork.fork_session`, reached only through `ForkDetacher.spawn`. Its callers:

| Command | Path | Threads alive at the fork |
|---|---|---|
| `unlit run --detach` (card, story, milestone) | `DetachRunService` → `HandOffService.hand_off` | None. The preflight is called directly, with no event loop. The hold is left before `hand_off`: `Lease.hand_off` stops and joins the heartbeat thread, and the exit of the hold closes the store, which joins its writer thread. |
| `unlit resume --detach` (card, milestone, story) | the same services | None, for the same reasons. |
| `unlit run --board --detach` | `DetachBoardService.run` | None. The board preflight is called directly and holds nothing. |

The worker threads of `asyncio.to_thread` exist only inside an `asyncio.run` of an attached run, or in the detached
child after its fork. No path forks from inside a loop, and `asyncio.run` joins its executor's threads when it ends.
A detached child starts agents and suites with `exec`, never with this fork.

### 6.2 Item 1, designed again: side files replaced under live connections

**What is proven** (by the review of the first draft, on the first draft's own design):

- When one thread opens a new connection while another thread's stale connection is still open in the process,
  SQLite gives the new connection the process's mapping of the deleted `-shm` together with the new `-wal`. A
  committed row is invisible to other processes and then gone. No lost-write check at the block's end fires. A
  fresh connection beside a stale one also gave `disk I/O error`.
- `SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE` does not stop the automatic checkpoint: a stale connection that wrote past
  1,000 pages left the database malformed.
- `setconfig` on a connection that waits for a lock froze every Python thread for the length of the wait.
- Today's code closes other threads' connections under them: `sqlite3.ProgrammingError`, or a segmentation fault.

So "each thread closes its own" is wrong, and so is "tell the others not to checkpoint". The rule that follows:
**no connection of a client is opened while a stale one of that client is open, and no connection is closed while
its thread is inside a block.**

Behaviour wanted:

- **F4.1 Who is inside.** The client counts the threads that are inside an outermost `connect()` block. A nested
  block does not count again and never waits.
- **F4.2 Who notices.** At every outermost entry, before the thread is counted, the client compares the side files
  as they are now with the ids kept beside **every** connection it holds: the thread's own, other threads', and
  those of threads that have ended. One that differs is stale. (Today only the thread's own is compared, so a
  thread with no connection opens a fresh one beside another thread's stale one.)
- **F4.3 The reopening.** The thread that finds a stale connection logs the warning of today, closes the door to
  new outermost blocks, and waits until no thread is inside one, at most the busy timeout (10 s). Then it closes
  every connection of the client without the checkpoint, forgets them, opens the door, and goes on as any entering
  thread: it opens a fresh connection. The connections are closed with the door shut and the client's lock free.
- **F4.4 Entering while the door is shut.** An outermost block waits until the door opens. It then finds no
  connection of its own and opens a fresh one. A second thread that notices while the door is shut is such a
  waiter: only one thread reopens.
- **F4.5 When the wait runs out.** The reopening thread opens the door, closes nothing, opens nothing, and raises
  `StaleConnectionsError`. Its own stale connection stays, so its next outermost block tries again. Never a fresh
  connection beside a stale one.
- **F4.6 The lost write stays loud.** A thread that was inside a block when the files were replaced goes on with
  its stale connection until the block ends. When an outermost block ends without an error, the connection's
  `total_changes` rose inside it and its side files were replaced or removed, the client raises `LostWriteError`.
  A block that ends with an error raises that error. A block that only read raises nothing. A connection that was
  closed under the block (`close()`, `close_all()`) is not judged: `total_changes` is not read on it.
- **F4.7** `close()`, `close_all()`, `close_every_connection()` and `peek()` keep their contract and their tests.
  A forked child gets a new lock and door, a count of nobody inside, and holds no connection, as today.

Each question the review asked, settled:

| Question | Answer |
|---|---|
| Nested blocks | Not counted, never compared, never made to wait: a thread inside a block that waited for the door would be waited for by the thread that shut it. |
| The noticing thread inside a block | Cannot be: the comparison is made only at an outermost entry, before the thread is counted. |
| Two threads notice at once | The door is shut under the client's lock by the first; the second sees it shut and waits (F4.4). |
| A thread inside a block of one client enters the other client while both reopen | Each wait ends after the busy timeout at the latest (F4.5), so the circle breaks with an error, not a hang. |
| The wait runs out | F4.5: an error, no reopening. |
| Threads that ended | They are inside no block (a block's exit always runs). Their connections are compared (F4.2) and closed with all the others (F4.3). |
| `total_changes` on a closed connection | Read at entry; at exit only when the connection is still the thread's and open (F4.6). |
| The reopening thread dies while the door is shut | Its `finally` opens the door. Only the death of the process skips it. |

The texts. `LostWriteError(sqlite3.ProgrammingError)` (what such a thread gets today is a `ProgrammingError`):

```
<path>: its -wal or -shm file was removed or replaced while this thread wrote; what this block committed is not in
the database
```

`StaleConnectionsError(sqlite3.OperationalError)`; it carries no SQLite code, so `is_busy` is false and no retry
takes it for "busy":

```
<path>: its -wal or -shm file was removed or replaced, and a thread was still inside a block after <seconds>s;
nothing was reopened
```

What this does not fix:

- **A block that is running when the files are replaced** still writes to the stale files until it ends. F4.6 says
  so afterwards. A block that writes more than 1,000 pages in that state can still leave the database malformed
  (the automatic checkpoint). Only blocks stop at their end.
- **The reader of `DbRunStore`** (6.4).
- **A thread that keeps a connection outside a block** is not seen as inside. No code of `unlit` does; the
  contract of `connect()` already forbids nothing here, so the docstring gains the sentence.

**Is it worth building? Recommendation: not now.**

- The one known way side files get replaced under a live process, a forked child with inherited connections, was
  fixed in 0.4.0, and 6.3 keeps it fixed. What is left is a person or a tool removing the files by hand, or a
  restore of the folder under a live run.
- The fix puts a lock, a count and a door on every block of both databases, with a timeout and a new error, and
  its correctness rests on counting exactly. The review needed a sketch and three stress runs to get it right, and
  the first draft got it wrong twice. That is touchier than the fault.
- It cannot protect `runs.db` in a live run (6.4), which is the database a run writes most.
- Today's behaviour in the rare case is a crash or a `ProgrammingError`: loud. A resume recovers.
- **Build it when** the warning `its -wal or -shm file was removed or replaced` shows in a log of a 0.4.0 or later
  process. Until then the story stays designed and unbuilt.
- If one part is wanted alone: F4.6 (card 6.1) is small, changes no path that works, and makes today's worst case
  (a write lost without a word in a thread that was not closed in time) loud.

### 6.3 Item 3: a fork while other threads hold a connection

- **F4.8** `fork_session` calls a new `close_for_fork()` in place of `close_every_connection()`. Every client is
  looked at first. When another **live** thread holds a connection of any client, it closes nothing and raises
  `ForkWithLiveConnectionsError(RuntimeError)`, before the pipe is made and before the fork:

```
cannot fork: thread <thread name> holds an open connection to <path>; a child forked now could lose a committed
write or hang inside SQLite
```

- Else, for every client, it closes the calling thread's connection and the connections of ended threads, so the
  child inherits no open database of the client.
- **F4.9** The error is a defect of the caller, not a state a person can reach (6.1). It propagates as it is.

Rejected: a warning (the harm is a lost write); refusing whenever any other thread is alive (the test workers of
`pytest-xdist` always have other threads, and they hold no connection). This card stands alone and does not need
6.2.

### 6.4 `runs.db`

`runs.db` **is** affected, in two ways.

- Through its client: every write. 6.2 and 6.3 cover it as they cover the board's database.
- Through `DbRunStore`'s own read-only connection, kept while the store is open, which is for the whole of a live
  run. It is a second connection of the process on the same files that the client does not know. The review showed
  the loss of 6.2 beside it: the client reopens, the reader stays stale, and the new connection gets the old
  mapping. 6.2 does **not** close it. To close it, the reader would have to enter and leave the client's count at
  every read, and `read_connection` hands the connection out for use from any thread, outside any block. That is
  a change of `DbRunStore`'s contract, not of the client. **Stated as a limit:** with 6.2 built, a live run's
  `runs.db` can still lose a committed write after its side files are replaced. It is the strongest reason for the
  recommendation of 6.2.
- At a fork: `close_for_fork` does not know the reader either. At every fork of 6.1 the store is closed. Not
  changed.
- `RunsDatabase.open_db` and `open_db_for_reading` open, use and close a connection in one call.

### 6.5 Item 5: locks and shared state a forked child inherits

A lock is a problem in a child only when it is **held** at the fork: by another thread, or by the forking thread
around the call of `detach`. By 6.1 no other thread is alive at a fork, and by reading no fork is made under a lock.

| Place | What it is | Can it happen today? |
|---|---|---|
| `runstore/adapters/db_run_holds.py` (`_lock`, `_open`) | guards the open holds | No: every hold is left before the fork. |
| `resources/.../governor_service.py` (`_lock`) | guards the in-process holds | No: no claim is in flight at a fork. |
| `harness/adapters/process_lock.py` (`RLock` per lock, `_LOCKS_GUARD`, `_HELD`) | repository and board locks | No: no fork is made inside a `held(...)` block. The `flock` descriptor is not inherited. |
| `workflow/adapters/workflow_compiler.py` (`_lock`) | guards the compilation cache | No: held only while a workflow compiles. |
| `kernel/stop.py` (`RLock`) | guards a run's stop | No: a stop is made for an engine, which the child builds after the fork. |
| `harness/domain/published.py` (`LaunchHandle._lock`) | guards a launch | No: launches happen in the engine. |
| `infra/process_fork.py` (`_open_write_ends`) | the pipe ends of children not yet let go | No: read and changed by the forking thread only. |
| `harness/.../isolation_service.py`, `workflow/adapters/profile_project_caps.py` (`_answers`) | a cache without a lock | Two threads can probe one key twice and store the same answer. Harmless; no fork involved. |
| `resources/.../sampler_service.py` (`_ring`) | the ring handle, made on first use | Two threads can make two handles; one is dropped. Harmless. |

**No card.**

### 6.6 Items 2 and 4

No card (section B). Item 2: side files replaced between the opening of a connection and the reading of their ids
go unnoticed. Item 4: `_CLIENTS` changed while it is read; `setconfig` waits while it holds Python's lock; ended
connections close with a checkpoint. With 6.2 built, the third part of item 4 goes away for stale connections
(F4.3 closes them without the checkpoint) and the second stays only for connections no thread is using.

## 7. Fault 5: a suite's memory counted about 1 GB too low when suites are slow

### 7.1 What happens today

`need_mb` is a step's largest process times `ceil(cpu seconds / wall seconds)`, and a class's cost is the 90th
percentile of the newest 50 steps. On a full machine four test workers get less CPU per second and count as three.
Measured in the brief: the largest suite needs 4,660 MB (median of 99; 5,015 at most), and the cost was 3,963 to
4,014 MB on 12-29 from 08Z to 20Z. Replayed for this design: since 12-28, 31% of the costs a claim was judged with
were below 4,700 MB.

### 7.2 Behaviour wanted

- **F5.1** The cost of a class is the larger of two: the 90th percentile of its newest 50 steps (`class_cost`, as
  today) and the 95th percentile of its newest 500 (`COST_LONG_WINDOW`, `COST_LONG_PERCENT`). With fewer than 500
  steps recorded the long window is all of them.
- **F5.2** The cost is never below today's. It rises as fast as today.
- **F5.3** With fewer than `COST_MINIMUM` steps the cost is the default, as today. A store that refuses gives the
  defaults, as today.
- **F5.4** `class_cost` and `need_mb` do not change. `StepCosts.recent` does not change. New: `settled_cost(uses,
  default)` beside `class_cost`, the port method `StepCosts.settled(kind)` for the newest `COST_LONG_WINDOW` steps,
  and `MachineService.costs` takes the larger.

### 7.3 The numbers

Replay over the 553 suites recorded (`~/.claude/afk/small-faults/cost3.py`, and the same again for this draft),
the long window taken together with the newest 50 at the 90th percentile:

| Long window | Gate cost since 12-28 (MB) | Falls below 4,700 after | Dear suites needed to raise it alone |
|---|---|---|---|
| none (today) | 3,963 to 5,280 | it did | 5 of 50 |
| 300 at 90% (first draft) | 5,120 to 5,280 | 32 slow suites | 31 |
| 500 at 90% | 5,140 to 5,280 | 160 | 51 |
| **500 at 95%** | **5,160 to 5,280** | **273** | **26** |
| the largest of 300 | not replayed here | 279 | 1: a single odd suite moves it |

- 171 suites ran in the last 24 hours of the data, so 273 slow suites in a row are about **a day and a half** of a
  full machine. The first draft's "three days" for 300 at 90% was wrong: that one falls after 32, a few hours.
- The fix buys a day and a half of a full machine, not certainty. After a real fall of the need, the governor
  stays careful for as long.
- **The agent class.** Its cost becomes 174 to 304 MB (today 98 to 214, with 500 at 90%: 159 to 304). At most 90
  MB more per agent step, against a default of 1,024 MB and a real need of a few hundred. It does not matter, and
  one rule for both classes is simpler than two.
- The numbers fit one machine and one week.

### 7.4 Decisions

- **The larger of two percentiles**, not a long window alone: alone it would rise slowly, and the first heavy
  suites of a new project would be counted late.
- **Two reads, not one of 500 cut in two**: an existing test pins the read of 50. `ShowStepCosts` allows 500, its
  largest.
- **Not the estimate itself.** The cause is that CPU per wall second is a poor count of processes on a full
  machine. Measuring the tree's memory directly changes the harness and the event, and is not small.

### 7.5 Cost of the read

Measured on the real `runs.db` (about 61,000 events, 3,200 of them `step_cost`), read-only, with the reader's own
query, the machine at load 17 to 18:

| Class | newest 50 | newest 300 | newest 500 |
|---|---|---|---|
| gate | 1.3 ms | 28 ms | 14 ms |
| agent | 0.4 ms | 4.0 ms | 4.7 ms |

The two gate figures were taken an hour apart and show the noise of a full machine more than the window: say 15
to 30 ms. The gate read is the slow one because five of six `step_cost` events are agents', and with 553 suites
recorded a window of 500 walks nearly all of them. Both classes are read at every claim and at every `unlit
status` of a live run: about 20 to 35 ms more per claim, under 1% of one core for a waiter that asks every 5
seconds. The read is made before the gate lock is taken (`_adaptive` reads the costs before `_take`).

### 7.6 README

"Resources", paragraph **Costs**: add "The cost of a class is the larger of the 90th percentile of its newest 50
steps and the 95th of its newest 500, so it rises at once and falls slowly."

## 8. Deliberately not fixed

| What | Why |
|---|---|
| A run already escalated by fault 1 (3.5) | No run in the store is in the state; the README names the way out. |
| A board that would work and is refused by fault 1's rule (3.6) | Each needs a branch deleted or moved by hand; the text's way out works. |
| A rebuilt card of a resumed story run | Story runs make no built-work check at all. |
| Comments lost before they are queued (4.3) | Scope decision; no comment in the store is lost. |
| A card whose two marks both failed (5.4) | It needs a tree read at the end; not small enough here. |
| The words "will retry" on a `done` run | Changing the text touches every exact-text test of the outbox. |
| The reader of `DbRunStore` beside a reopened client (6.4) | It needs a change of `DbRunStore`'s contract. |
| A block already running when side files are replaced (6.2) | Blocks stop only at their end. |
| Items 2, 4 and 5 of the SQL client's list (6.5, 6.6) | Scope decision; item 5 cannot happen today. |
| The cost estimate itself (7.4) | Not small. |
| A second done comment of a card built twice in one run | Found on the way: the key `<run>/<card>/done` is used once. |

## 9. Tests

Every test works in `tmp_path` or the sandbox of `tests/fakes/edges.py`; none sleeps, none reads a clock. The plan
names each test and what it proves.

| Fault | Tier | Proves |
|---|---|---|
| 1 | unit | the walk by recorded bases and short ids; each row of 3.1 as a candidate or not; the two texts |
| 1 | integration | what git clears and what it does not; the preflight's order (F1.5) |
| 1 | whole run | a, b, c, g refused live and by the resume, nothing recorded; d and h built |
| 2 | unit, whole run | the flush list; the brief's `p2` ends with no pending row |
| 3 | unit, integration | which marks the end pass writes; `todo` left alone |
| 3 | whole run | the brief's `p3`; a person's `todo`; another process's card; a flush that raises; a story run |
| 4 | threads and real forks | F4.1 to F4.9, each by a thread or a child held at the moment that matters |
| 5 | unit, integration | the larger of the two; the default; the view of `unlit status` |

Existing tests that change their expected answer: the two of 5.5, and no other.

## 10. Open questions for the owner

1. **Fault 3, two existing tests gain warnings (5.5).** Accept the two changed lists, or take the alternative that
   changes no test and leaves a comment that failed alone `pending`?
2. **Fault 1, a board an existing test row describes is now refused (3.7, first row).** The row itself still
   passes. Is refusing that board, one step after the function the row tests, acceptable without changing the row?
3. **Fault 1, refuse or rebuild (3.4).** A built card that is open again and cannot be built on the plan's base is
   refused, with the advice to set it `done` and add a new card. The README promised "built again". The
   alternative, building it from scratch under a new branch name, is a repair.
4. **Fault 4, build the reopening at all (6.2)?** The recommendation is no, until the warning is seen in a log.
5. **Fault 5.** Is a day and a half of a full machine enough, or should the measurement itself be changed first?

## 11. Who decided what

- **The brief** sets the limits: small, refuse rather than repair, no new command or option.
- **The shepherding session**, after the review: the scope decisions of section B, and the direction of 6.2 and
  the numbers of 7.2, which the review tried.
- **The session that wrote this document:** everything else. Nothing here was decided by the owner; section 10
  lists what the owner may want to decide.
