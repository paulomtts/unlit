# Five small faults: design

Date: 2026-12-30. Status: design, not reviewed, not built. Written on `dev` `ee5f83ba`.
Plan: `docs/superpowers/plans/2026-12-30-small-faults.md`.
Source: the brief `~/.claude/afk/small-faults/brief.md` and its probes, and
`~/.claude/afk/live-board-3/landing/sql-client-later.md` for fault 4.

Five faults found while the live board landed. Each is its own story: any of them can be left out, and no story
needs another. Every fix is a refusal with a clear text, or one more pass of code that exists. There is no new
command, option, event kind or exit code, and nothing stored changes shape.

Built after the slot line (milestone `ca745332`) has landed on `dev`: that milestone changes
`resources/application/services/governor_service.py`, `bootstrap/app.py` and the README section "Resources", and
fault 5 touches the same README section. No card here edits a file the slot line's plan changes, the README aside.

## 1. What was checked for this design

- Probes `test_p1` and `test_p1b` of the brief were run again on `ee5f83ba`: both end `escalated` with
  `only 3 of 5 commits on ... carry their Plan-Hash trailer`, as the brief says.
- Two more probes were written and run once, then deleted (section 3.1): a card that is **not** the first of its
  story fails the same way, and a rebuilt first card whose story's blocker gained a card is built without a fault.
- `runs.db` was read with `mode=ro`: no phase of the 105 runs in it carries the text `carry their Plan-Hash`; the
  cost of reading 300 step costs was measured (section 7).
- Everything else is from reading the code. Fault 4 was not reproduced here; "proven" there means proven by the
  review that wrote `sql-client-later.md`.

## 2. Where the code says otherwise than the brief

| Brief | Code | Consequence |
|---|---|---|
| Fault 1, cause: `_begun` judges no card that is the first of its story. | True, and not the whole cause. A built card that is open again is judged by `_judged` (its row is still `done` at the replan), which also passes a first card; and a card that is **not** first passes `_holds` when its branch holds *more* than the card the board now puts before it (probe: `a1, a2, a3` built, `a2` deleted, `a3` set `todo` and blocked by `a1`: `a3` is driven from `a1`'s branch and fails the review). | The rule is about every card to be built again, not about first cards (3.2). |
| Fault 1, idea: refuse when the recorded base is not the base the plan gives. | That refuses boards that work today: a blocker story that gained a card (the story's root moves from `a2` to `a3`; probe: the run ends `done`), and a new `blocked_by` edge onto a started story (README: "its stack does not move"). | Refuse only when the plan's base does not **hold** the recorded one (3.2). |
| Fault 1, idea: the advice `cancel card X and add it again`. | For a card whose row is `done`, a cancel keeps its work in the stack (README, "Cancel a built card"). The advice fits a started card only. | Two texts (3.4). |
| Fault 2b: the walk writes the row `done` in `step_runner`. | The write is `step_runner.record_status`, called by `workflow/adapters/pygents_engine.py:112` when the walk ends. The lane's `recorder.subtask_done` writes `done` a second time. | None for the design: the walk's write comes first, as the brief says. |
| Fault 2b: a resume looks for an outbox row under the done key. | `enqueue_comment` is `ON CONFLICT(project_id, key) DO NOTHING`. | No look-up and no new port method: the resume queues, and a key that exists is left as it is (4.2). |
| Fault 3: repair once more. | `MarkRepairService.repair` writes `done` over a `todo` too. That is right while a lane runs and wrong at the end of a run. | A second method that writes over `in_progress` only (5.2). |
| Fault 4: `runs.db` has its own code, with its own fork hook. | Half true. `bootstrap/app.py:496` builds a `SqliteClient` for `runs.db`, and **every write** to `runs.db` goes through it: the writer thread of `DbRunStore` runs its jobs on the client's connection (`_drain` ends with `self._client.close()`), and `DbLeases`, `DbEvents`, `DbOutbox`, `DbProjects` and `RunQueries` take the same client. Only the schema (`RunsDatabase.open_db`) and the read connection of `DbRunStore` are opened outside the client. | `runs.db` has every weak spot of the client, and the cards of fault 4 fix both databases at once (6.5). |
| Fault 4: `close_every_connection()` must refuse with another live thread. | `test_closing_every_connection_closes_the_connection_of_each_thread_and_the_next_use_opens_a_fresh_one` pins that it closes a live thread's connection. | `close_every_connection` and `close_all` stay as they are; the fork gets a function of its own (6.3). |
| Fault 4, item 1: each thread closes its own connection "by a generation number". | Each thread already compares the side files of its own connection at every outermost `connect()`. | No generation number: the comparison each thread makes is enough, and is right where the number is wrong (6.2). |
| Fault 4, reviewer's fix of item 2: stamp right after the WAL switch. | Three tests hook `SqliteClient._side_file_ids` and need its first call in `_open` to come after the connection is registered. | The early stamp is read by a module function, not by that method (6.4). |
| Fault 5: `ShowStepCosts` allows 1 to 500; read 300. | `test_runstore_step_costs.py` pins `ShowStepCosts("gate", 50)` for `recent`. | `recent` stays; the port gains a second method for the long window (7.2). |

## 3. Fault 1: a card built again on a branch that holds foreign work

### 3.1 What happens today

A card the run built or started has a branch. When the board changes so that the card is built again from another
base, the branch is checked out as it is (`WorktreeService.ensure`: "an existing one is checked out as it is"), and
the review counts the commits between the new base and the branch. Commits of other cards that the old base held
are counted and do not carry the card's Plan-Hash: the review blocks, the run ends `escalated`, and a resume does
the same.

Three ways in, each reproduced:

| # | Board change while another story runs | Card built again | New base | Branch was cut from |
|---|---|---|---|---|
| a | `a1` deleted, `a2` set `todo` | `a2`, first of its story | `main` | `a1`'s branch |
| b | `b1` set `todo`, story B unblocked from story A | `b1`, first of its story | `main` | A's tip |
| c | `a2` deleted, `a3` set `todo` and blocked by `a1` | `a3`, not first | `a1`'s branch | `a2`'s branch |

A board that works today, and must go on working:

| # | Board change | Card built again | New base | Branch was cut from |
|---|---|---|---|---|
| d | `b1` set `todo`, `a3` added at the end of blocker story A | `b1` | `a3`'s branch | `a2`'s branch, which `a3`'s holds |
| e | started story B gets a `blocked_by` edge onto A | B's first card | A's tip | `main`, which every branch holds |
| f | story B gets a second blocker | B's first card | `base-<B>` | A's tip, which the merged base holds |

The rows of a card that is planned again are written with the new base (`PlanRecordService.record_plan`, an upsert
of `base_branch`). After the fault the row of `a2` says `main`: the record no longer shows the fault.

### 3.2 Behaviour wanted

- **F1.1** A plan is refused when it would build a card on a base that does not hold the base the card's branch was
  cut from. "A card" is a subtask of the plan that is open (neither finished nor out of play), is not in play
  outside the milestone, and whose row in the run `has_begun` (a `done` row included), under any story row but
  `integrate`.
- **F1.2** "Holds" is decided by names, with no git: the base the plan gives the card is the recorded base, or the
  recorded base is among the branches the plan's base stands on. A branch of the plan stands on: its own base, and
  what that stands on; a merged base `base-<story>` stands on the run's base branch and on the tip of each of the
  story's blockers, and what those stand on; the run's base branch stands on nothing.
- **F1.3** The refusal is one text of `built_work_problems`, so it reaches a live run as `board_change_refused` and
  the comment on the milestone card, and `unlit resume` as `CardShapeError: built work: ...`, with the same words.
- **F1.4** The rule is judged last: a card that an existing rule (1 to 7 of `built_work_problems`) names gets that
  text and no second one.
- **F1.5** A refused plan records nothing, so the row keeps the base the branch was cut from, and every later look
  (each minute of a waiting run, each resume) answers the same text.
- **F1.6** Boards d, e and f are planned and built as today.

### 3.3 Decision

**The plan is refused; nothing is repaired.** Rejected:

- *Build the card from the recorded base.* The stack would then differ from the board without a word.
- *Reset the branch to the new base.* It throws away work that a card of another story may stand on (in way a, `b1`
  was cut from `a2`'s branch).
- *Compare the two bases for equality* (the brief's idea): it refuses boards d, e and f.
- *Ask git whether the branch holds another card's commits.* It would also see a run that is already in the state
  (3.5), but it puts git into a rule that is pure logic today, for a state no run in the store is in.

Why names are enough. A plan that is accepted writes the plan's base into the row. By F1.1 that base holds the
base the row had. So, from the first plan on, the row's base always holds the commit the branch was really cut
from, and "the plan's base holds the row's base" implies "the plan's base holds the branch's cut". The rule can
refuse a board that would work (an edge case of 3.6); it cannot accept one that fails, for a run whose every plan
was judged by it.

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

Each is one line in the code. `<id>` is the full card id, the branches are as recorded and as planned. The second
text ends with the advice rules 6 and 7 already give. The first does not offer a cancel: a canceled built card keeps
its work in the stack, so "cancel and add again" would not do what it says.

### 3.5 A run that is already in this state

A run that escalated at the review before this fix has the wrong base in its row (`main` for `a2`). The rule sees
nothing: `unlit resume` plans, drives the card and ends `escalated` again with the Plan-Hash text. This is not
fixed in code. The README gets a row for that text: cancel the card and add it again (its row is not `done`, so its
work is left out and the new card gets a new branch), then resume. No run in the store is in this state (section 1).

After the fix no run gets into the state: the plan is refused before anything is recorded.

### 3.6 Edge cases

- **The card's branch was deleted by hand.** The plan is refused although a new branch would be cut cleanly. The
  text's way out works. Not worth a git read.
- **A legitimate move, then a move back.** Board d is accepted and the row of `b1` then says `a3`. If `a3` is
  deleted afterwards and `b1` set `todo` again, the plan is refused although the branch was cut from `a2`. Safe,
  rare, and the text's way out works.
- **A card with an edited text.** Its branch belongs to an older plan and `docs_commit` raises
  `SharedStaleBranchError` today. With the rule the plan is refused first; that error stays for a story run.
- **A resumed story run** (`unlit run --story`) makes no `built_work_problems` check, today and after. Not changed.
- **A card finished on the board** (not open) is never judged: nothing is built, so nothing is counted.
- **A merged base whose blocker was removed** still holds that blocker's work, because a merged base only grows
  (`BasesService.build` reuses the branch). The rule compares names, the name is the same, the plan is accepted,
  and the card is built without a fault. That the removed blocker's work stays is so today and is not changed.

### 3.7 README rows that change

- "A running milestone follows its board", row *Delete a built card*: add "A built card after it that you also set
  back to `todo` is **refused**: its branch holds the deleted card's work."
- Same table, row *Set a built card back to `todo`*: "... the card is built again when no built or started card
  stands after it **and the cards and blockers before it are as they were when it was built**, else the plan is
  **refused**."
- "Changing the board of a paused run", row *Set a built card back to `todo`*: the same condition.
- The table of refusals in that section: two new rows, one per text of 3.4, and one row for
  `only N of M commits on B carry their Plan-Hash trailer` on a card that was built before: "an older `unlit` built
  the card again on a branch that holds another card's work. Cancel the card and add it again, then resume."

## 4. Fault 2: comments lost after a kill

### 4.1 What happens today

- **2a.** A resume flushes the pending comments of the cards of its plan (`milestone_card_ids`). A story canceled
  while its card was in hand is not in the plan, so a comment queued for that card before a kill stays `pending`
  for ever, and the run ends `done`.
- **2b.** The walk records the subtask `done`; then the lane composes the card's comments and queues them. A kill
  between the two leaves a `done` card with no comment and no queue row. The resume does not drive the card again.

### 4.2 Behaviour wanted

- **F2.1** The start flush of a resumed milestone run or story run also covers the cards of the run's own rows:
  each story row's card and each subtask row's card, whatever the plan holds. It stays **one** flush, so one failed
  post is counted once.
- **F2.2** A fresh run flushes as today.
- **F2.3** Before that flush, a resumed run queues a short done comment for each subtask row that is `done`, under
  a story row other than `integrate` and `bases`, whose card is on the milestone's tree and is not one the plan
  will build. The key is the done comment's own (`<run>/<card>/done`), so a card that has its done comment, posted,
  pending or abandoned, gets nothing.
- **F2.4** A card that is no longer on the board gets no short comment. A comment that was queued for it before it
  was deleted fails at most three flushes, one per resume, each a warning, and is then `abandoned` (the outbox's
  existing limit). It makes no noise for ever, and it is no longer silently `pending`.

### 4.3 Decisions

- **One flush over a wider list**, not a second flush by run id: two flushes would count one board failure twice,
  and three counts abandon a comment. Rejected too: flushing by run id alone, which would stop posting an earlier
  run's comments on the plan's cards, as the start flush does today.
- **Queue and let the key decide**, not a look-up of the outbox: no new port method, and no window between the
  look and the write.
- **The short comment says only what the rows know.** The results of the walk died with the process.

### 4.4 The text

The short done comment, rendered as the done comment is (`render`, with the same first and last line):

```
unlit · done · run <run id>
branch: <branch>
the run ended before it wrote this card's comment; unlit status <run id> has the details of the build
unlit-key: <run id>/<card id>/done
```

### 4.5 What is still lost

A kill in the same instant also loses, for that one card: the comment `unlit: review needed, this card was edited
while it was built` and its notice `card_edited_while_running`; the comment of a card canceled while it was built
and its notice; the comment of a card whose story was canceled while it was built. They cannot be written later:
the text the card started with is gone, and "canceled while built" cannot be told from "canceled after it was
built". The escalation comment of a card is lost the same way, and that card is built again by the resume, which
comments again. A card run (`unlit run --card`) is not changed: its resume already flushes by run id.

### 4.6 README rows that change

- Row *Edit the title or description of the card being built*: the sentence in brackets becomes "(A run killed in
  the instant after a card ended loses this comment. The resume writes a short done comment for the card.)"
- One sentence under "What shows": a resume posts the comments its run queued for cards that are no longer in its
  plan; a comment for a deleted card is abandoned after three resumes.

## 5. Fault 3: a mark that stays unwritten after a database lock

### 5.1 What happens today

Another process holds the board's database while a card ends. `mark_done`, the done comment and the lane's repair
fail, each with a warning. The lock goes away. The run ends `done`; the board keeps the card and its story
`in_progress`, and the comment stays `pending` with the words "will retry". A `done` run cannot be resumed, so
nothing retries. A later run of the milestone would read the card as open.

### 5.2 Behaviour wanted

- **F3.1** At the clean end of a milestone run, before Integrate, and at the clean end of a story run, the run
  writes `done` on each card whose row it recorded `done` and that the board shows `in_progress`. Each write is the
  warning and the notice `mark_repaired` of today: `re-applied the mark 'done' on <card>: the board said
  'in_progress'`.
- **F3.2** A card the board shows in any other status is left as it is: `todo`, `blocked`, `canceled`, `archived`,
  `merged`, `done`. In particular a card a person set back to `todo` after its lane ended stays `todo` (README, row
  *Set a built card back to `todo`*).
- **F3.3** Then the run flushes once, over the same cards its start flush covers, with the final plan.
- **F3.4** Neither step can fail the run. A repair that raises is the warning the lane gives today: `could not
  repair the marks of story <story id>: <type>: <message>`, and the next story is still tried. A flush counts a
  board refusal as today; any other error of the flush propagates, as at the start.
- **F3.5** The clean end only. A run that ends escalated, paused, canceled or refused can be resumed, and the resume
  repairs and flushes.

### 5.3 Decisions

- **`in_progress` only.** The run itself writes `in_progress` when a card starts, and nothing else of the run leaves
  a built card there. It is the rule `built_tree` uses for a resume ("a built card the board shows `in_progress` is
  finished"). Rejected: the lane's `repair`, which also writes over `todo`.
- **A story run too.** The fault and the missing way back are the same, and the rule reads only the board's status.
- **Before Integrate.** Integrate can take long and can escalate; the marks should be right before it starts.

### 5.4 Edge cases

- **Both marks failed** (`in_progress` at the start and `done` at the end): the card reads `todo`, and the end pass
  leaves it, because `show` does not tell when a card was last written, so it cannot be told from a `todo` a person
  set. The warnings of the failed marks are in the report. Not fixed.
- **The lock is still held at the end.** The repair warns, the flush counts one more failure. With the lane's own
  attempt that is two of three; a comment reaches `abandoned` only when a third attempt fails too, and the report
  says so.
- **A person sets `todo` between the read and the write of one card.** A few milliseconds; the mark overwrites it.
  The lane's repair has the same window today.
- **A pending comment after a `done` run** is posted by the start flush of the next run of the milestone, as today.
  The words "will retry" in the warning stay; they are true in that sense only.
- **Cost.** One `show` per `done` row of the run, at the end, and one query of the outbox.

### 5.5 README rows that change

- The paragraph that starts "When the board missed the `done` mark of a built card": add "A run that ends `done`
  writes the mark itself before Integrate, for each card the board still shows `in_progress`, and posts the
  comments still queued."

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

So item 3 and item 5 describe states no path reaches. Item 3 gets a refusal that keeps it so (6.3); item 5 gets no
card (6.6).

### 6.2 Item 1: closing another thread's connection (HIGH, proven)

Today a thread that finds its `-wal` or `-shm` file replaced calls `close_all(checkpoint=False)`: it closes the
connections of **other** threads. A thread that runs a statement at that moment fails with
`sqlite3.ProgrammingError` or the process dies with a segmentation fault.

Behaviour wanted:

- **F4.1** A connection is closed only by the thread it belongs to, or after that thread has ended. `connect()`
  never closes another live thread's connection.
- **F4.2** A thread that finds, at an outermost `connect()`, that the side files its connection was opened with
  were replaced closes its own connection without the checkpoint and opens a new one, with the warning of today
  (`<path>: its -wal or -shm file was removed or replaced; reopening the connection`). Every other thread finds the
  same about its own connection at its own next outermost `connect()`, by the same comparison.
- **F4.2a** The thread that notices also tells every other connection of the client, once each, not to checkpoint
  when it closes (`setconfig(SQLITE_DBCONFIG_NO_CKPT_ON_CLOSE, True)`; it closes none of them). A stale connection
  that is closed late, by its own thread, after its thread ended, or when the process ends, then never writes its
  old WAL into the database and never removes the side files the new connections use. Today this is done by
  closing them all at once; closing by thread alone would leave an idle thread's stale connection to be closed
  with a checkpoint when the process ends.
- **F4.3** The ids of the side files a connection was opened with are kept beside the connection, not only in the
  thread's own values, so they outlive the thread. A connection of an ended thread whose side files were replaced
  is closed without the checkpoint and without the removal of the side files (item 4, third part).
- **F4.4 The lost write stays loud.** A thread in the middle of a block keeps its connection until the block ends:
  what it commits there goes to a file no other connection reads. When an outermost block ends without an error
  and the connection's `total_changes` rose inside it, the client compares the side files once more; when they were
  replaced it raises `LostWriteError`. A block that ends with an error raises that error, not this one. A block
  that only read raises nothing.
- **F4.5** `close_all` and `close_every_connection` keep their contract and their tests. No code of `unlit` calls
  them any more; they stay for the tests that pin them.

`LostWriteError(sqlite3.ProgrammingError)`, in the same file, with the text:

```
<path>: its -wal or -shm file was removed or replaced while this thread wrote; what this block committed is not in
the database
```

It is a `ProgrammingError` because that is what such a thread gets today (`Cannot operate on a closed database`),
so every caller that handles the fault today handles it after. It is not an `OperationalError`: the retry of
`DbRunStore` must not read it as "busy".

Decision. Each thread closes its own connection (the review's fix), **together with** F4.4 in one card, and
**without the generation number** the review and the brief name. Each thread already compares its own side files
at every outermost `connect()`; a number shared by the client adds nothing to that, and at the end of a block it is
wrong: a thread that opened its connection after the files were replaced, but before another thread noticed, would
be told its write was lost when it was not. Rejected too: closing by thread without F4.4, which turns today's loud
failure into a silent lost commit; and a lock around every statement, which would serialise the board and the run
store.

F4.2a is this design's, not the review's, and is from reading only: that a connection closed when the process ends
checkpoints an old WAL into the database was not reproduced here. Card 4.1 has a test for it and a stop condition.

What F4.4 does not catch: files replaced after the check at the end of a block lose nothing; a block that wrote,
hit an error and was told the error has lost its write and is not told twice.

### 6.3 Item 3: a fork while other threads hold a connection (HIGH if reached, proven)

- **F4.6** `fork_session` calls a new `close_for_fork()` in place of `close_every_connection()`. For every client it
  closes the calling thread's connection and the connections of ended threads, so the child inherits no open
  database of the client. When another **live** thread holds a connection of any client, it closes nothing and
  raises `ForkWithLiveConnectionsError(RuntimeError)`, before the pipe is made and before the fork:

```
cannot fork: thread <thread name> holds an open connection to <path>; a child forked now could lose a committed
write or hang inside SQLite
```

- **F4.7** The error is a defect of the caller, not a state a person can reach (6.1). It propagates as it is.

Rejected: a warning (the harm is a lost write); refusing whenever any other thread is alive (the test workers of
`pytest-xdist` always have other threads, and they hold no connection).

### 6.4 Items 2 and 4: side files replaced while a connection opens; three small ones

- **F4.8** (item 2, MEDIUM, proven) `_open` reads the side files' ids once right after the migrations ran on the new
  connection and once after the connection is registered. When the first reading named a file and the two differ,
  the files were replaced while the connection opened: the connection is closed without the checkpoint and opened
  again, with the warning `<path>: its -wal or -shm file was replaced while the connection opened; opening again`.
  After three such openings in a row `_open` raises `sqlite3.OperationalError` with
  `<path>: its -wal or -shm file was replaced at each of 3 openings`.
- The first reading uses a module function, not `SqliteClient._side_file_ids`: three existing tests replace that
  method to act "right after the next connection was registered", and its first call in `_open` must stay there.
- This narrows the window; it does not close it. A replacement between SQLite's own `open` of the file and the
  first reading is still not seen. SQLite does not give the descriptor's inode.
- **F4.9** (item 4) `_CLIENTS` is read and changed under one module lock, and a forked child gets a new one.
  Ended connections whose side files were replaced close without the checkpoint (F4.3). The third part of
  item 4 stays: `setconfig` on a connection another thread is using waits for that thread's statement while it
  holds Python's lock, for at most the busy timeout (F4.2a needs the call; it is the price of not closing).

### 6.5 Does `runs.db` have the same weak spots?

Yes, through its client: section 2. Every card of this story fixes both databases. Outside the client:

- `RunsDatabase.open_db` and `open_db_for_reading` open, use and close a connection in one call. No thread keeps
  one, so items 1 and 2 do not apply.
- The read connection of `DbRunStore` is kept while the store is open, read-only, used under the store's own lock.
  It is never closed by another thread (item 1 does not apply) and never writes (no write can be lost). It is not
  known to `close_for_fork`. At every fork of 6.1 the store is closed. A fork with an open store would hand the
  child an open database: the child's hook makes the store inert but cannot close the descriptor. Not changed: no
  path reaches it, and the guard would have to live in `infra` and know a class of `runstore`.

### 6.6 Item 5: locks and shared state a forked child inherits

A lock is a problem in a child only when it is **held** at the fork: by another thread, or by the forking thread
around the call of `detach`. By 6.1 no other thread is alive at a fork, and by reading no fork is made under a lock.

| Place | What it is | Can it happen today? |
|---|---|---|
| `runstore/adapters/db_run_holds.py` (`_lock`, `_open`) | guards the open holds | No: every hold is left before the fork. |
| `resources/.../governor_service.py` (`_lock`) | guards the in-process holds | No: no claim is in flight at a fork; the parent has not started a step. |
| `harness/adapters/process_lock.py` (`RLock` per lock, `_LOCKS_GUARD`, `_HELD`) | repository and board locks | No: no fork is made inside a `held(...)` block. The `flock` descriptor is not inherited. |
| `workflow/adapters/workflow_compiler.py` (`_lock`) | guards the compilation cache | No: held only while a workflow compiles, on the thread that compiles. |
| `kernel/stop.py` (`RLock`) | guards a run's stop | No: a stop is made for a run's engine, which the child builds after the fork. |
| `harness/domain/published.py` (`LaunchHandle._lock`) | guards a launch | No: launches happen in the engine. |
| `infra/process_fork.py` (`_open_write_ends`) | the pipe ends of children not yet let go | No: read and changed by the forking thread only. |
| `harness/.../isolation_service.py` (`_answers`), `workflow/adapters/profile_project_caps.py` (`_answers`) | a cache without a lock | Two threads can probe the same key twice at once and store the same answer. Harmless; no fork involved. |
| `resources/.../sampler_service.py` (`_ring`) | the ring handle, made on first use | Two threads can make two handles at once; one is dropped with its descriptor open until it is collected. Harmless; the ring file has its own at-fork hook. |

**No card.** Nothing in the table can happen today, and F4.6 refuses the one fork that would make the first rows
reachable through the client. A guard that refuses every fork with a second thread alive is rejected in 6.3.

## 7. Fault 5: a suite's memory counted about 1 GB too low when suites are slow

### 7.1 What happens today

`need_mb` is a step's largest process times `ceil(cpu seconds / wall seconds)`, and a class's cost is the 90th
percentile of the newest 50 steps. On a full machine four test workers get less CPU per second and count as three.
Measured in the brief: the largest suite needs 4,660 MB (median of 99; 5,015 at most), and the cost was 3,963 to
4,014 MB on 12-29 from 08Z to 20Z. Replayed again for this design over the 549 suites recorded: since 12-28, 31% of
the costs a claim was judged with were below 4,700 MB.

### 7.2 Behaviour wanted

- **F5.1** The cost of a class is the larger of two costs: `class_cost` of its newest 50 steps and `class_cost` of
  its newest 300 (`COST_LONG_WINDOW`). With fewer than 300 steps recorded the long window is all of them.
- **F5.2** The cost is never below today's cost. It rises as fast as today and falls only when fewer than a tenth of
  the newest 300 steps are that high.
- **F5.3** With fewer than `COST_MINIMUM` steps the cost is the default, as today. A store that refuses gives the
  defaults, as today.
- **F5.4** `class_cost` and `need_mb` do not change. `StepCosts.recent` does not change; the port gains
  `StepCosts.settled(kind)`, the newest `COST_LONG_WINDOW` steps, and `MachineService.costs` takes the larger.

Replay of the rule over the same data: the gate cost since 12-28 is 5,120 to 5,280 MB and never below 4,700 (today:
3,963 to 5,280). The agent cost is 149 to 214 MB (today: 98 to 214).

### 7.3 Decisions

- **The larger of two percentiles**, not a longer window alone: a window of 300 alone would also rise slowly, and
  the first heavy suites of a new project would be counted late.
- **Two reads, not one of 300 cut in two**: an existing test pins the read of 50. The second read costs what it
  costs; the first is 1 ms.
- **Not the estimate itself.** The cause is that CPU per wall second is a poor count of processes on a full
  machine. Measuring the tree's memory directly is a change of the harness and of the event, and is not small.

### 7.4 Cost of the read

Measured on the real `runs.db` (60,816 events, 3,209 of them `step_cost`), read-only, with the query of
`DbStepCostsReader`, the machine at load 17:

| Class | newest 50 | newest 300 |
|---|---|---|
| gate | 1.3 ms | 27.6 ms |
| agent | 0.4 ms | 4.0 ms |

The gate read is slow because five of six `step_cost` events are agents': the index is walked back over about
1,800 rows to find 300 suites. Both classes are read at every claim and at every `unlit status` of a live run, so
a claim costs about 32 ms more. A waiter asks every 5 seconds: under 1% of one core per waiter. The read is made
before the gate lock is taken (`_adaptive` reads the costs before `_take`), so it does not lengthen the lock. It
grows with the share of agent events, not with the size of the store.

### 7.5 Limits of the number 300

- It fits one machine and one week. In the replay 200 is not enough (lowest cost 3,987 MB) and 300 is (5,120).
- It does not hold through a long full spell: after about 270 slow suites in a row, some three days at the rate of
  this week, the long window falls too. The fix buys days, not certainty.
- After a real fall of the need (a suite made lighter) the governor stays careful for about 270 suites.
- The cost is one number per class for the machine: a heavy project sets it for all, as today.

### 7.6 README rows that change

"Resources", paragraph **Costs**: add "The cost of a class is the larger of the 90th percentile of its newest 50
steps and that of its newest 300, so it rises at once and falls slowly."

## 8. Deliberately not fixed

| What | Why |
|---|---|
| A run already escalated by fault 1 (3.5) | No run in the store is in the state; the README names the way out. |
| A rebuilt card of a resumed story run (3.6) | Story runs make no built-work check at all; a rule for them is a design of its own. |
| The review comments lost with a kill (4.5) | They cannot be written again from what is stored. |
| A card whose two marks both failed (5.4) | It cannot be told from a `todo` a person set. |
| The words "will retry" on a `done` run (5.4) | Changing the text touches every exact-text test of the outbox for one case. |
| The read connection of `DbRunStore` at a fork (6.5), the places of item 5 (6.6) | No path reaches them. |
| The window that item 2 leaves (6.4) | SQLite does not expose what would close it. |
| `setconfig` that waits for another thread's statement (6.4) | F4.2a needs the call; the wait is bounded by the busy timeout. |
| The cost estimate itself (7.3) | Not small. |
| A second done comment of a card built twice in one run | Found on the way: the key `<run>/<card>/done` is used once, so the second is dropped. Not one of the five. |

## 9. Tests

Every test works in `tmp_path` or the sandbox of `tests/fakes/edges.py`; none sleeps, none reads a clock. The plan
names each test and what it proves.

| Fault | Tier | Proves |
|---|---|---|
| 1 | unit | the branches a plan's branch stands on; each row of 3.1 as a row of the built-work table, with the exact text |
| 1 | whole run | ways a, b, c refused in a live run and by the resume with the same text, nothing recorded; board d built |
| 2 | unit | the flush list; which rows get a short comment; its text |
| 2 | whole run | the brief's `p2` ends with no pending row; a kill between the row and the queue leaves one short comment |
| 3 | unit, integration | which marks the end pass writes; `todo` left alone |
| 3 | whole run | the brief's `p3` ends with the board `done` and the comment posted; a person's `todo` kept; a story run |
| 4 | unit with threads and real forks | F4.1 to F4.9, each by a thread or a child held at the moment that matters |
| 5 | unit, integration | the larger of the two; the default; the view of `unlit status` |

No existing test is edited except where the plan says "add".

## 10. Open questions for the owner

None blocks the plan. Two choices were made here that the owner may want to make differently:

1. **Fault 1, a built card that is open again and cannot be built on the plan's base (3.4).** The text tells the
   person to set it `done` again and add a new card for the change. The README promised "the card is built again".
   The alternative is to build it again from scratch on a new branch name, which is a repair, not a refusal.
2. **Fault 5, the number 300 (7.5).** It is fitted to one week of one machine. Is a fix that holds for about three
   full days enough, or should the measurement itself be changed first?

## 11. Who decided what

The brief sets the limits (small, refuse rather than repair, no new command or option). Every decision in this
document was made by the session that wrote it, from the code and the measurements named. Nothing here was decided
by the owner; section 10 lists what the owner may want to decide.
