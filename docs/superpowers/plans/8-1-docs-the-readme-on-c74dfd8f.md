# 8.1 docs: the README on a milestone that follows its board — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A person who edits the board of a running milestone finds in `README.md` what the run does with each edit.

**Architecture:** Docs only. One new part `### A running milestone follows its board` in `README.md`, right before
`### Changing the board of a paused run`, and small fixes to five other parts of `README.md` that today say a
milestone run plans once. No code, no test, no other file changes.

**Tech Stack:** GitHub-flavoured Markdown; `grep`, `awk`, `git diff`, a short Python link check; the gates
`uv run ruff check` and `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/8-1-docs-the-readme-on-c74dfd8f.md` (copied in full at the end of this plan).

## Global Constraints

- Only `README.md` changes (besides this spec and plan). No code, no test, no other file.
- The README describes what the code does. Where the design and the code differ, the code is right.
- Plain English: short sentences, active voice, one word for one thing.
- A line is at most 120 characters. A Markdown table row cannot wrap, so the README already has table rows over 120
  characters; the rule is checked on every added line that is not a table row (a line not starting with `|`).
- No `@` before a name. No `#` comment is added anywhere.
- Do not touch `architecture/`, `tests/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, nor the README parts
  `## Repository profile` (and its subparts), `### Checking a board`, `### The checker loop` and `## Resources`.
- The README's terms: **built** (the run finished it), **started** (worked on, not finished), **unstarted**,
  **finished** (`done` or `merged`), **out of play** (`canceled` or `archived`), **open**, **live**.
- Numbers from the code: the board is read every minute (`BLOCKER_POLL_SECONDS`, 60); 30 refused reads in a row with
  the same refusal (`BOARD_WAIT_POLLS`, 30); 240 refused reads in all (`BOARD_WAIT_LIMIT`, 240).
- STEP LIMIT: never run the whole suite or whole folders; the verify step runs `uv run pytest -q -n 4`.

## Review Focus

1. A row of the design's section 9 table left out, or stated more strongly than the code acts (for example "a built
   card set back to `todo` is built again" without the lane condition). Step 8 compares the rows one by one.
2. The 30 and 240 reads mixed up: 30 is *in a row with the same refusal*, 240 is *refused reads in all, whatever the
   refusals*. Step 9 greps both sentences.
3. A new prose line over 120 characters. Step 9 checks every added non-table line.
4. A broken anchor: `#a-running-milestone-follows-its-board`, `#changing-the-board-of-a-paused-run`, `#runs`.
   Step 9 runs a link check over the whole README.
5. A touched untouchable part (`## Repository profile`, `### Checking a board`, `### The checker loop`,
   `## Resources`) or a file other than `README.md`. Step 9 checks the diff's hunks and file list.

---

### Task 1: README — a running milestone follows its board

**Files:**
- Modify: `README.md:719-737` (`**What a run claims.**`: the `--milestone` row, the lead-in and the second bullet)
- Modify: `README.md:739-760` (`### Changing the board of a paused run`: lead-in, a sentence on the tables, the mark
  line at about 771-772)
- Create (inside `README.md`): `### A running milestone follows its board`, inserted right before line 739
- Modify: `README.md:816-817` (`### A board run follows the board`, bullet **What it takes.**)
- Modify: `README.md:844-871` (`### Card text a run reads`: one new bullet)
- Modify: `README.md:975-978` (`**Putting the board right.**`: two bullets)
- Test: none (docs only; the card forbids tests). Proof is the manual checks of Step 9 and the gates.

Line numbers are those of the base commit; they shift as you edit. Find each place by the quoted text, not by the
number.

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: the heading `### A running milestone follows its board`, anchor `#a-running-milestone-follows-its-board`.
  Card 8.2 (the ADR) may link to it.

- [ ] **Step 1: Record the "before" state (the failing check)**

Run:

```bash
grep -n 'plans once, when it starts\|does not notice a board edit\|whatever the board says\|its claims are fixed when it starts\|Two stories are not$' README.md
grep -c 'board_replan\|board_change_refused\|board_fault_known\|card_edited_while_running\|card_canceled_while_running' README.md
grep -n '^### A running milestone follows its board' README.md
```

Expected: the first command prints 4 lines (about 731, 735, 741 and 817); the second prints
`0`; the third prints nothing. These are what the card must change.

If you are unsure about a fact while writing, read it again in the code:
`unlit/modules/runs/application/services/replan_service.py` (lines 47, 50 and 145-189: the wait),
`unlit/modules/runs/application/logic/replan_comments.py` (`compose_board_refused`: the milestone card comment),
`unlit/modules/runs/application/services/lane_service.py` (lines 136-150: a card read again after its walk),
`unlit/modules/runs/application/logic/in_hand_comments.py` (the card comments),
`unlit/modules/runs/application/services/milestone_engine_service.py` (lines 230 and 479: `board_fault_known`; a
story run gets no watch). If the code does something the new text does not say, in a way a person would lose work
by, stop and report it.

- [ ] **Step 2: Insert the new part (C1)**

In `README.md`, find the end of the **What a run claims** bullets (the line
`  the new story in.` just before `### Changing the board of a paused run`). Insert the block below between that
blank line and the heading `### Changing the board of a paused run`, with one blank line before and after it:

```markdown
### A running milestone follows its board

A milestone run reads its board while it runs, and plans again when the work left to do has changed. Every
milestone run does this: `unlit run --milestone`, each milestone of `unlit run --board`, a run started with
`--detach`, and `unlit resume` of a milestone run, attached or with `--detach`. `unlit run --story` and
`unlit run --card` plan once, when they start. A story run still reads each card's text when it starts the card, and
flags a card that was edited or canceled while it was built, as a milestone run does.

- **When the run looks.** The run reads the board right before a card starts. It plans again only when the work left
  to do changed: a card added, removed, canceled, finished, reordered or moved, an open card put below a subtask, or
  a story whose cards cannot be put in one order. A new title, a new description, a story's status and a move between
  `todo` and `in_progress` never make it plan again. An edit you undo before the next read is no change.
- **The cards in hand finish.** When the board changed, no new card starts. The cards being built go on to their
  end. Then the run plans again from the board.
- **An accepted plan.** The run records one `warning` `board_replan`, with the lists `added` and `removed`, and posts
  no comment. The run's claims become those of the new plan in one step.

| You do | The run does |
|---|---|
| Add a subtask, chained after the last one | The cards in hand finish. Then the run plans again and builds the new card in its place. `unlit watch` shows one `board_replan` warning. |
| Add a subtask and do not chain it | No new card starts: the run waits (below). The milestone card gets a comment with the shape problem. Chain the card and the run goes on within a minute. |
| Put a new card before the card being built, or before a built card | **Refused** when the card in hand has ended: `card X is open and stands before card Y, which this run already built`. Move the new card after the built cards. |
| Add a story with subtasks | As for a new subtask. The story runs in the level its `blocked_by` edges give. |
| Add a subtask under a `done` story | It is built. The story turns `in_progress` when the run plans, then `done` again. |
| Cancel an unstarted card that is the last of its chain | It is never built. |
| Cancel an unstarted card in the middle of a chain | The plan is refused until the next card is blocked by the one before the canceled card. The run waits, then builds the next card on the card before. |
| Reorder unstarted cards | They are built in the new order, each stacked on the one before. |
| Edit the title or description of an unstarted card | Nothing happens now. The card is built from the new text. |
| Edit the title or description of the card being built | It goes on with the text it started with and ends `done`. It gets the comment `unlit: review needed, this card was edited while it was built`. |
| Cancel the card being built | It goes on and ends. The card stays `canceled`; its work stays in its story's stack and is integrated. A comment names the branch. Leave its `blocked_by` edges as they are; to drop the work, revert its commits in a later card. |
| Cancel the story of the card being built | That card ends as planned and gets a comment. No other card of the story starts, and the run does not merge the story's tip. Work another story already stands on stays. The report warns `the work of card X is left out: ...`. |
| Cancel a story whose cards are all built, before Integrate starts | The run plans again without it. Its tip is not merged, and the report warns for each built card. |
| Set an unstarted card `done` by hand | **Refused** unless its branch exists and holds the card before it. To skip a card, cancel it. |
| Set a story `done` by hand while it has open cards | Its cards are built all the same, and the story is opened again. To skip the story, cancel it. |
| Swap two built cards, or move a built card to another story or milestone | **Refused** at the next replan, by the built rules of [Changing the board of a paused run](#changing-the-board-of-a-paused-run), and by `unlit resume` with the same text. When nothing else changes, the run does not plan again and integrates the card where it was built. |
| Set a built card back to `todo` | While its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`). After that lane ended, nothing happens by itself; at the next replan the card is built again when no built or started card stands after it, else the plan is **refused**. To be sure: `unlit pause`, set it, `unlit resume`. |
| Block a started story by another story | The run plans again. The story's unstarted cards wait for the new blocker: after it ended when it is open, not at all when it escalates. The story's stack does not move. |
| Edit one story while another story has an old fault (a finished card of an earlier run whose branch is gone, a `done` story with a forgotten open card) | The run plans again for your edit. The old fault is a warning `board_fault_known`, and the `done` story stays closed. A resume after a kill judges everything in full and can refuse it. |
| Add a card to a `done` story that also holds a forgotten open card | The story is opened again and both cards are built: the story gained an open card. |
| Add an open card below a subtask | **Refused**: the shape check names the card. Move it under its story. |
| Move an unstarted card to another milestone that also runs | The run it left drops it at its next replan and frees it. The run that gets it waits until the card is free; after 30 minutes it ends `escalated`. |
| Start `unlit run --card` or `--story` on a card the run plans | Refused with `ClaimedError`, also for a card the run took in a replan. |
| Add a card to the milestone while a `--card` run builds it | The milestone run waits while that run is live. When it has ended the card is `done`, and it is taken as built only if its branch holds the card before it. |
| Cancel or archive a card an earlier run finished | The run plans again without it. When a card stands after it, block that card by the one before, or the plan is refused. |
| Rename a finished card | Nothing changes: the cards after it keep stacking on its branch. |
| Change the board after one story escalated | The other stories finish what they planned and stop only before a card that is now out of play or finished. The `unlit resume` that follows plans from the board. |
| Change anything after Integrate started | Not seen. The run ends; the next run takes the change. |
| `unlit pause` or `unlit cancel` | As at any time. While the run waits for the board, it takes up to a minute. |
| Change the board under `unlit run --story` or `unlit run --card` | The run builds what it planned. A story run reads each card's text when it starts it, and flags a card edited or canceled while it was built. |

**When the board cannot be planned, the run waits.** A refused plan does not end the run at once:

- No new card starts. The cards in hand finish.
- For each distinct refusal, the run records one `warning` `board_change_refused` and posts one comment on the
  milestone card. The comment quotes the refusal, says that the board is read again every minute and that after 30
  reads with this refusal (30 minutes) the run ends escalated, and names `unlit resume RUN_ID` for when the board
  is fixed.
- The run reads the board again every minute (`BLOCKER_POLL_SECONDS`, 60). When the board can be planned, the run
  goes on by itself.
- After 30 refused reads in a row with the same refusal (`BOARD_WAIT_POLLS`), or after 240 refused reads in all,
  whatever the refusals (`BOARD_WAIT_LIMIT`), the run ends `escalated`, with no integrate branch. Fix the board, then
  run `unlit resume RUN_ID`. A resume of the same board is refused with the same text.
- A card another live run holds (`ClaimedError`) and a story blocked by an open card outside the milestone are
  refusals too. The whole run waits, not only that story.
- `unlit pause` and `unlit cancel` work while the run waits. They take up to a minute.

**What shows.** Each notice is a `warning` event with a `code` and a `text`; `unlit watch` shows it.

| Code | Extra keys | Comment |
|---|---|---|
| `board_replan` | `added`, `removed` | none |
| `board_change_refused` | none | on the milestone card, once for each distinct refusal |
| `board_fault_known` | none | none; the text is in the report's `warnings`, once |
| `card_edited_while_running` | `fields` | on the card: `unlit: review needed, this card was edited while it was built`, with the changed fields |
| `card_canceled_while_running` | `status`, `branch` | on the card: its branch, that its work stays in its story's stack, to leave its `blocked_by` edges as they are, and to revert its commits in a later card to drop the work |

A card that was built again and edited again gets its own review comment. A card whose story was canceled while the
card was built gets a comment and no notice.

**What was on the board when the run started.** An edit does not stop or widen a fresh run because of something that
was on the board when the run started and that the edit did not touch. A story is **touched** when the run's first
plan did not hold it, or when its live subtasks differ from that plan's: their ids, their order, or, for a card this
run neither built nor began, whether it is finished. A touched story is judged in full, as a resume judges it. An
untouched story is judged as the start judged it: its old faults are `board_fault_known` warnings, never a refusal.
A story that was `done` at the start and is `done` now stays closed, unless it gained an open card: a new open card,
or a card this run built or began that is set back to `todo`. Some checks hold for every story, touched or not: the
shape, the outside blockers, this run's own work and the claims. A resume after a kill judges every story in full, so
it can refuse what the fresh run let pass.

**A new `blocked_by` edge onto a started story.** Its cards that have not started wait for the blocker, and its stack
does not move: its cards do not see the blocker's work, and Integrate merges both stories.
```

- [ ] **Step 3: Fix `### Changing the board of a paused run` (C2)**

3a. Replace these two lines:

```markdown
A milestone run plans once, when it starts or is resumed. It does not notice a board edit by itself. To change the
plan of a running milestone:
```

with:

```markdown
A running milestone reads its board and plans again by itself; see
[A running milestone follows its board](#a-running-milestone-follows-its-board). Pause it first for the two edits a
live run does not reliably act on: a built card set back to `todo`, and a started card that is to be built again from
another text. To do that:
```

The three numbered steps after it stay as they are.

3b. Find the line:

```markdown
**unstarted** otherwise.
```

and replace it with:

```markdown
**unstarted** otherwise. The two tables below are also the rules by which a replan of a running milestone refuses a
board.
```

3c. Replace these two lines:

```markdown
When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`; a
card you set to `todo` after the run finished it is left as you set it.
```

with:

```markdown
When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`. In a
paused run, a card you set to `todo` after the run finished it is left as you set it; a live run writes `done` again
while the card's story's lane runs.
```

- [ ] **Step 4: Fix `**What a run claims.**` (C3)**

4a. Replace the row:

```markdown
| `unlit run --milestone M` | `card:M`, every story the run plans, every remaining subtask, and `branch:<prefix>-integrate` |
```

with:

```markdown
| `unlit run --milestone M` | `card:M`, every story the run plans, every remaining subtask, and `branch:<prefix>-integrate`; at every replan the claims follow the new plan |
```

4b. Replace these lines:

```markdown
any story it plans. A subtask already `done`, and every subtask of a closed story, adds no claim. Two stories are not
claimed by a milestone run:

- a `canceled` or `archived` story, which the run does not plan. A story run of it plans nothing and drives nothing.
- a story added after the milestone run started: its claims are fixed when it starts. A story run of the new story
  can run beside it, and the running milestone run does not integrate that story. A resume of the milestone run takes
  the new story in.
```

with:

```markdown
any story it plans. A subtask already `done`, and every subtask of a closed story, adds no claim. One story is not
claimed by a milestone run:

- a `canceled` or `archived` story, which the run does not plan. A story run of it plans nothing and drives nothing.

A story added while the milestone runs is taken, with its claims, when the run plans again. While a story run of that
story is live, the milestone run waits for it: the claim refuses the plan.
```

The `unlit resume RUN_ID` row ("so with the cards and stories added since") stays as it is.

- [ ] **Step 5: Fix `### A board run follows the board` (C4)**

Replace these two lines of the bullet **What it takes.**:

```markdown
  dependent not started moves to the base branch. A started milestone is never changed or interrupted: it keeps the
  prefix and the base it started with, and runs to its end whatever the board says.
```

with:

```markdown
  dependent not started moves to the base branch. A started milestone keeps the prefix and the base it started with.
  Inside it, the cards follow the board; see
  [A running milestone follows its board](#a-running-milestone-follows-its-board).
```

- [ ] **Step 6: Fix `**Putting the board right.**` (C5)**

6a. Replace these lines:

```markdown
- *can run at the same time*: `unlit block` the later subtask by the earlier one; the order a run takes is the order
  the edges give. After canceling a subtask in the middle of a chain, block the next one by the one before the
  canceled card.
```

with:

```markdown
- *can run at the same time*: `unlit block` the later subtask by the earlier one; the order a run takes is the order
  the edges give. After canceling a subtask in the middle of a chain, block the next one by the one before the
  canceled card. Until then, a running milestone waits for the fix: no new card starts.
```

6b. Replace the one line:

```markdown
- To insert a subtask in the middle of a chain: add it with `unlit add --title <title> --parent <story> --blocked-by <card before>`, then run `unlit block <card after> --by <new card>`, and only then `unlit check` (between the two steps the story is a fork and the check refuses it).
```

with:

```markdown
- To insert a subtask in the middle of a chain: add it with
  `unlit add --title <title> --parent <story> --blocked-by <card before>`, then run
  `unlit block <card after> --by <new card>`, and only then `unlit check` (between the two steps the story is a fork
  and the check refuses it). Between the two steps, a running milestone waits for the fix too: no new card starts.
```

- [ ] **Step 7: Add a bullet to `### Card text a run reads` (C6)**

At the end of the bullet list of `### Card text a run reads` (after the bullet **A note card may end with no
commit.**, whose last line is `  worktree: the run does not commit or copy it.`), add one bullet:

```markdown
- **A card edited while it is built keeps its text.** The card goes on with the title and description it started
  with and ends `done`. The run records a `warning` `card_edited_while_running` that names the changed fields, and
  posts the comment `unlit: review needed, this card was edited while it was built` on the card. A card not yet
  started is built from the text it has when it starts; see
  [A running milestone follows its board](#a-running-milestone-follows-its-board).
```

- [ ] **Step 8: Search for other false lines (C7) and compare the table with the design**

Run:

```bash
grep -n 'plans once\|plan once\|does not notice\|whatever the board\|never changed\|fixed when it starts\|takes the new story in' README.md
```

Expected: only lines that are now true: the new part's "`unlit run --card` plan once, when they start", and
`unlit run --milestone "<M>" ... # see the plan once the board is right` (it does not match `plan once`; if your
grep shows it, it is a true line). Any other match that says a milestone run plans once or does not notice edits,
outside `## Repository profile`, `### Checking a board`, `### The checker loop` and `## Resources`, is fixed in the
words of Step 2.

Then compare the `| You do | The run does |` table row by row with the design's section 9:

```bash
git show docs/live-board-3-spec:docs/superpowers/specs/2026-12-28-live-board-3-design.md | sed -n 789,825p
```

Expected: 30 design rows, each with one README row that says the same and no more (the design's "Block a story
that already started" row is split between its table row and the closing **A new `blocked_by` edge** paragraph).

- [ ] **Step 9: Run the manual checks (the passing check)**

```bash
git diff --name-only
```

Expected: `README.md` only (the spec and this plan are untracked or already committed by `docs_commit`).

```bash
git diff -U0 README.md | grep '^+[^+]' | cut -c2- | grep -v '^|' | awk 'length > 120'
```

Expected: prints nothing (no added prose line over 120 characters).

```bash
git diff -U0 README.md | grep '^+[^+]' | grep '@[A-Za-z]'
```

Expected: prints nothing.

```bash
grep -n 'plans once, when it starts\|does not notice a board edit\|whatever the board says\|its claims are fixed when it starts\|Two stories are not$' README.md
```

Expected: prints nothing.

```bash
for c in board_replan board_change_refused board_fault_known card_edited_while_running card_canceled_while_running; do
  printf '%s %s\n' "$c" "$(grep -c "$c" README.md)"
done
```

Expected: each code with a count of at least 1.

```bash
grep -n '30 refused reads in a row with the same refusal\|240 refused reads in all' README.md
```

Expected: both phrases found, in the same bullet of the wait list (30 goes with "in a row with the same refusal",
240 with "in all").

```bash
uv run python - <<'EOF'
import pathlib
import re

text = pathlib.Path("README.md").read_text()
text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)


def slug(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


heads = {slug(m.group(1)) for m in re.finditer(r"^#+ (.+)$", text, re.M)}
print(sorted({a for a in re.findall(r"\]\(#([^)]+)\)", text) if a not in heads}))
EOF
```

Expected: `[]`. If it lists an anchor this card did not add, leave it and name it in your report.

```bash
git diff -U0 README.md | grep '^@@'
```

Expected: no hunk inside `## Repository profile` (lines 46-382), `### Checking a board`, `### The checker loop` or
`## Resources` (from `### Checking a board` to the end of the file, about line 990 onwards before the edit). Every
hunk lies between `**What a run claims.**` and `**Putting the board right.**`.

- [ ] **Step 10: Run the lint and architecture gates**

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: both pass (no code changed). Do not run the test suite here: the verify step runs
`uv run pytest -q -n 4`.

- [ ] **Step 11: Commit**

```bash
git add README.md
git commit -m "docs(readme): a running milestone follows its board"
```

---

## Self-review

- **Spec coverage.** C1 items 1-7 → Step 2 (who gets it; how it looks; the table; the wait; what shows; what was on
  the board; the new `blocked_by` edge). C2 → Step 3 (3a lead-in, 3b tables sentence, 3c mark line). C3 → Step 4.
  C4 → Step 5. C5 → Step 6. C6 → Step 7. C7 → Step 8. Every row of the spec's "Tests" table → Steps 9 and 10, except
  `uv run pytest -q -n 4`, which the verify step runs (STEP LIMIT).
- **Facts 1-11** each appear in Step 2: 1 (intro), 2-4 (bullets), 5 (the wait), 6-7 (table rows and what shows),
  8 (table row and the note under what shows), 9 (`board_fault_known` row and what shows), 10 (the paragraph),
  11 (table row and the closing paragraph).
- **Placeholders.** None: every README edit is given as exact old and new text.
- **Consistency.** The anchor `#a-running-milestone-follows-its-board` is the same in Steps 2-7 and 9. The terms
  built, started, unstarted, finished, out of play are used as the README defines them.

## The spec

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
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8aa7bcb0 -->
