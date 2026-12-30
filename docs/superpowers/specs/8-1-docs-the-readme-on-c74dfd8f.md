# 8.1 docs: the README on a milestone that follows its board

Card `c74dfd8f`, plan card 8.1, requirement `R-DOCS` of the parent design
(`docs/live-board-3-spec:docs/superpowers/specs/2026-12-28-live-board-3-design.md`, section 2, line 230).

## Goal

A person who edits the board of a running milestone finds in `README.md` what the run does with each edit.

Only `README.md` changes. No code, no test, no other file. About 120 lines of Markdown, added and changed.

## Inherited constraints

- The README describes what the code does. Where the design and the code differ, the code is right; the difference
  goes in the review notes (card text, "Rules").
- "Every milestone run gets the feature ... `unlit run --story` and `unlit run --card` plan once" (design section 1,
  lines 189-191; `R-SCOPE`, line 225).
- The edit table is the design's section 9 (lines 789-825), in the README's words.
- The wait: design section 1, lines 167-172; `R-WAIT` (line 222).
- The notice codes and comments: design section 7 (lines 741-753).
- What was on the board when the run started: design D14 (lines 432-482); `R-KNOWN` (line 229); section 1,
  lines 192-197.
- Plain English: short sentences, active voice, one word for one thing. A line is at most 120 characters. No `@`
  before a name. No `#` comment is added anywhere (none is needed: no code changes).
- Do not touch `architecture/`, `tests/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, nor the README parts on
  `unlit.toml` (`## Repository profile` and its subparts), the checker (`### Checking a board`,
  `### The checker loop`) or the resources (`## Resources`).

## Facts read in the code (the README states these)

Each fact names where it is read. The README states the behavior, not the file.

1. **Who follows the board.** Every milestone run: `unlit run --milestone`, each milestone of `unlit run --board`, a
   detached run, and `unlit resume` of a milestone run, attached or with `--detach`. A story run and a card run plan
   once (`milestone_engine_service.py`: lanes of a story run get no watch). A story run still reads each card's text
   when it starts it, and after a card's walk reads the card again and flags it (`lane_service.py:136-150`), as for
   a milestone run.
2. **When the run looks.** Right before a card starts, the run reads the board (`plan_watch_service.py:60`, `pick`).
   It plans again only when the work left to do changed: a card added, removed, canceled, finished, reordered or
   moved, an open card put below a subtask, or a tree that cannot be ordered. A title, a description, a story's
   status and a move between `todo` and `in_progress` never make it plan again. A change undone before the next
   look is no change.
3. **The cards in hand finish.** When the board changed, no new card starts; the cards being built go on to their
   end; then the run plans again from the board.
4. **An accepted replan** records one `warning` notice `board_replan` with the lists `added` and `removed`, and posts
   no comment (`replan_service.py`, around line 271). The run's claims become those of the new plan in one step.
5. **A refused replan: the wait** (`replan_service.py:47`, `:50`, `:145-189`):
   - no new card starts; the cards in hand finish;
   - once per distinct refusal text the run records `warning` `board_change_refused` and posts one comment on the
     milestone card (`replan_comments.py`, `compose_board_refused`): the board cannot be planned, the refusal
     quoted, the board is read again every minute, after 30 reads with this refusal (30 minutes) the run ends
     escalated, and `unlit resume RUN_ID` once the board is fixed;
   - the board is read again every minute (`BLOCKER_POLL_SECONDS`, 60). When it can be planned, the run goes on by
     itself;
   - after 30 refused reads in a row with the same text (`BOARD_WAIT_POLLS`), or 240 refused reads in all whatever
     the texts (`BOARD_WAIT_LIMIT`), the run ends `escalated`, with no integration;
   - `unlit resume RUN_ID` of the same board is refused with the same text;
   - a card another live run holds (`ClaimedError`) and a story blocked by an open card outside the milestone are
     refusals too: the whole run waits.
   - `unlit pause` and `unlit cancel` work during the wait; they take up to a minute.
6. **A card edited while it was built** (`lane_service.py`, `in_hand_comments.py`): the card goes on with the text
   it started with and ends `done`. The run records `warning` `card_edited_while_running` (key `fields`) and posts
   `unlit: review needed, this card was edited while it was built` with the changed fields. A second build that was
   edited again gets its own comment.
7. **A card canceled or archived while it was built:** it goes on and ends; the card stays `canceled` (the run never
   writes over `canceled` or `archived`); its work stays in its story's stack and is integrated. The run records
   `warning` `card_canceled_while_running` (keys `status`, `branch`) and posts a comment naming the branch, saying to
   leave its `blocked_by` edges as they are, and to revert its commits in a later card to drop the work.
8. **The story of the card being built canceled:** that card ends as planned; it gets a comment (no notice): no
   other card of the story starts, the run does not merge the story's tip, work another story stands on stays. The
   report warns `the work of card X is left out: ...`.
9. **`board_fault_known`** (`milestone_engine_service.py:230`, `:479`): a replan of a run that started fresh met a
   fault of a story no edit touched. One `warning` per distinct text per run, with no story id; the text is in the
   report's `warnings` once.
10. **What was on the board when the run started** (D14): a story is touched when the run's first plan did not hold
    it, or when its live subtasks differ from that plan's: their ids, their order, or whether a card this run neither
    built nor began is finished. A touched story is judged in full, as a resume judges it. An untouched story is
    judged as the start judged it: its old faults are `board_fault_known` warnings, never a refusal. A story that was
    `done` at the start and is `done` now stays closed, unless it gained an open card (a new open card, or a card
    this run built or began set back to `todo`). A resume after a kill judges every story in full and can refuse
    what the fresh run let pass. Always judged, touched or not: the shape, the outside blockers, this run's own
    work, the claims.
11. **A new `blocked_by` edge onto a started story:** the run plans again; the story's cards that have not started
    wait for the blocker (after it ended when it is open; not at all when it escalates). The stack does not move:
    the cards do not see the blocker's work; Integrate merges both stories.

If the engineer finds the code doing something these facts or design section 9 do not say, in a way a person would
lose work by, they stop and report it (card text, "Stop, and say so"). The exploration found no such case.

## Required README changes

### C1. New part `### A running milestone follows its board`

Placed right before `### Changing the board of a paused run` (today `README.md:739`), after the claims bullets.
Its anchor is `#a-running-milestone-follows-its-board`. It holds, in this order:

1. **Who gets it** (fact 1): the four milestone runs, then one sentence that `--story` and `--card` plan once, and
   one that a story run still reads each card's text when it starts it and flags a card edited or canceled while it
   was built.
2. **How it looks** (facts 2-4): before a card starts; only a change of the work left plans again; cards in hand
   finish; one `board_replan` warning; claims follow the new plan.
3. **A table `| You do | The run does |`** with one row for each row of design section 9 (lines 793-825), in the
   README's words. The rows keep the README's terms (built, started, unstarted, finished, out of play) and link to
   [Changing the board of a paused run](#changing-the-board-of-a-paused-run) where a row is "refused by the built
   rules". The rows the design marks **Refused** say "Refused" and give the way out. The row on a built card set back
   to `todo` says: while its story's lane runs, `done` is written again at the lane's end (warning `mark_repaired`);
   after the lane ended, nothing by itself; to be sure, pause, set it, resume.
4. **The wait** (fact 5), as a short list: no new card starts, the cards in hand finish, one comment on the milestone
   card per distinct refusal and the warning `board_change_refused`, one read a minute, 30 reads with the same
   refusal or 240 refused reads in all, then `escalated`; `unlit resume` refuses the same board with the same text;
   pause and cancel take up to a minute.
5. **What shows**: a table or list of the five `warning` codes, each with its extra keys and whether a comment comes
   with it: `board_replan` (`added`, `removed`; no comment), `board_change_refused` (milestone card comment),
   `board_fault_known` (no comment; in the report's `warnings`), `card_edited_while_running` (`fields`; review
   comment on the card), `card_canceled_while_running` (`status`, `branch`; comment on the card). One line for the
   story canceled under a card in hand: a comment, no notice (fact 8).
6. **A paragraph "What was on the board when the run started"** (fact 10), with a bold lead-in of that text.
7. **One line on a new `blocked_by` edge onto a started story** (fact 11): its cards wait for the blocker, its stack
   does not move.

### C2. `### Changing the board of a paused run`

- The lines "A milestone run plans once, when it starts or is resumed. It does not notice a board edit by itself. To
  change the plan of a running milestone:" are replaced. The new text says: a running milestone follows its board
  (link to the new part); pause first for the edits the live run does not reliably act on, a built card set back to
  `todo` and a started card to be built from another text. The three numbered steps stay, as the way to do that.
- The tables stay. One sentence says they are also the rules a replan of a running milestone refuses by.
- "a card you set to `todo` after the run finished it is left as you set it" says that this holds for a paused run
  (a live run writes `done` again while the card's story's lane runs).

### C3. `**What a run claims.**`

- The `unlit run --milestone M` row adds that the claims follow the plan at every replan.
- The bullet "a story added after the milestone run started: its claims are fixed when it starts. ..." is removed.
  In its place, a sentence after the list: a story added while the milestone runs is taken, with its claims, when
  the run plans again; while a story run of it is live, the milestone run waits for it (the claim refuses the plan).
- The lead-in "Two stories are not claimed by a milestone run:" counts one: "One story is not claimed by a milestone
  run:", and the remaining bullet (`canceled` or `archived`) stays.

### C4. `### A board run follows the board`

"A started milestone is never changed or interrupted: it keeps the prefix and the base it started with, and runs to
its end whatever the board says." becomes: a started milestone keeps the prefix and the base it started with; inside
it, the cards follow the board (link to the new part).

### C5. `**Putting the board right.**`

- The bullet on *can run at the same time*, after "block the next one by the one before the canceled card", adds:
  until then, a running milestone waits for the fix (no new card starts).
- The insert bullet adds: between the two steps, a running milestone waits for the fix too.

### C6. `### Card text a run reads`

A new bullet: a card edited while it is built keeps the text it started with, ends `done`, and is flagged
(`card_edited_while_running` and a review comment); a card not yet started is built from the text it has when it
starts.

### C7. Other false lines

The engineer searches `README.md` for other lines that say a milestone run plans once or does not notice edits
(`plans once`, `plan once`, `does not notice`, `whatever the board`, `never changed`, `fixed when it starts`,
`takes the new story in`) and fixes each outside the untouchable parts. The `unlit resume RUN_ID` row of the claims
table ("so with the cards and stories added since") stays true and stays.

## Out of scope

- Code and tests: none change. The engine behavior belongs to stories 1-7 of this milestone.
- ADR 0002 (a milestone run plans again inside itself): card 8.2.
- The README parts on `unlit.toml`, the checker and the resources.
- `CHANGELOG`, version, release: none.

## Tests

No test is added or changed: the card is docs only, and the card forbids tests. No test reads the repository's
`README.md` (the acceptance tests write their own sandbox README). Proof is by reading and by the gates:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q -n 4` stays green | the verify step's gate | proves no code or test changed by accident |
| `uv run ruff check` stays green | lint gate | same |
| `uv run xarch check --strict` stays green | architecture gate | same |
| `git diff --name-only` lists only `README.md` (and this spec and its plan) | manual, in the plan | the card's file rule |
| `awk 'length > 120' README.md` prints nothing new | manual, in the plan | the 120-character rule |
| `grep -n '@[A-Za-z]' ` on the diff's added lines prints nothing | manual, in the plan | the no-`@` rule |
| `grep -n 'plans once, when it starts\|does not notice a board edit\|whatever the board says\|its claims are fixed when it starts\|Two stories are not$' README.md` prints nothing | manual, in the plan | each false line is gone |
| `grep -n 'board_replan\|board_change_refused\|board_fault_known\|card_edited_while_running\|card_canceled_while_running' README.md` finds each code | manual, in the plan | the codes are named |
| every `](#...)` link added resolves to a heading of the README | manual, in the plan | links work on GitHub |

## For the planner

One task is enough: all changes are in one file and a reviewer would judge them together. Its steps: read the code
facts again where unsure, write C1, apply C2-C7, run the manual checks above, then `uv run ruff check` and
`uv run xarch check --strict` (no test run in a step: the verify step runs the gate). The Review Focus of the plan
should name: a row of the section 9 table left out or stated more strongly than the code acts; the 30 versus 240
reads mixed up; a line over 120 characters; a broken anchor; a touched untouchable part.
