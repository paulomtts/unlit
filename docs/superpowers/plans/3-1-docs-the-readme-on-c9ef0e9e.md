# 3.1 docs: the README on the order of waiting steps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A person who sees a step wait for a slot finds in `README.md`, section `## Resources`, who goes first and why.

**Architecture:** One prose change to `README.md` below the heading `## Resources`: two sentences added to the
paragraph "**Only new starts are withheld.**", and two new paragraphs, "**The line.**" and "**After an upgrade.**",
between "**The limit.**" and "**The machine file.**". No code, no test, no other file.

**Tech Stack:** Markdown; gates `uv run ruff check`, `uv run xarch check --strict` (the verify step runs
`uv run pytest -q -n 4`).

**Spec:** `docs/superpowers/specs/3-1-docs-the-readme-on-c9ef0e9e.md` (copied in full below).

## Global Constraints

- Only `README.md` changes, and in it only lines below `## Resources`. Every other sentence and section stays.
- The existing sentences of "**Only new starts are withheld.**" stay, word for word.
- A line is at most 120 characters.
- No at sign before a name.
- Reasons in backticks as the code spells them: `limit`, `memory`, `project ceiling`, `line`, `busy`.
- Plain English: short sentences, active voice, one word for one thing ("place", "line", "ask", "waiting text").
- Do not show or imply the place in `unlit status` (it is not shown).
- No time bound is promised: the line bounds asks, not time.
- Not touched: code, tests, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, the
  version, the release notes, `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`.
- Stop if the change passes 350 lines by `git diff -M --numstat` (plans and specs not counted), or if a sentence would be
  false for the code as built.

## Review Focus

- A reader sees `(line)` and thinks the step is stuck behind a dead run: the text must say a killed run's places stop
  counting at the next ask, and a frozen run's are passed after a bounded number of asks.
- A reader sees `; line fault: ...` and fears the limits are off: the text must say only the order is lost; the limit,
  memory check and ceiling still decide.
- A reader with slots free sees steps of other runs wait under `gates_max`/`agents_max` elsewhere: the text must explain
  the yield to waiters held at a profile ceiling.
- A reader upgrades while runs are live: the text must say old runs keep the old rule until their process ends, and how
  to get out (end the stuck run, or pause and resume).
- A reader looks for their place in `unlit status`: the text must not suggest it is shown.

Each line is pinned by a check in Task 1, Step 3 (a `grep` for the sentence that covers it), as no test reads this
prose.

---

## The spec

(Full text of `docs/superpowers/specs/3-1-docs-the-readme-on-c9ef0e9e.md`.)

## 3.1 docs: the README on the order of waiting steps (plan card 13)

Card `c9ef0e9e`. Kind: docs. Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec`; read it with
`git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`.
Line numbers below are of that file.

### 1. Goal

A person who sees a step wait for a slot finds in `README.md`, section `## Resources`, who goes first and why.

### 2. What changes

Only `README.md`, and in it only the section that starts at the heading `## Resources` (today at about line 1323; it
runs to the end of the file). Find each paragraph by its bold first words, not by a line number. About 30 lines of
Markdown are added or changed. No code, no test, no other file.

#### 2.1 The paragraph "**Only new starts are withheld.**"

Keep every sentence it has now. Add, after the sentence on the waiting text and before "It asks again every 5 seconds"
or right after it (writer's choice, the text must read in order):

- A step that was refused keeps its place. A step refused later does not start before it, whatever its project or
  run, unless the earlier step does not take its turn (see "**The line.**"). Inherited: L1 (design line 27).
- The reason `line` means: this step could start, and an earlier step is ahead. Inherited: L11 (line 37), D2 (line 53).

#### 2.2 A new paragraph "**The line.**", right after "**The limit.**" and before "**The machine file.**"

It says, each in plain short sentences:

1. The place is per step, not per run. Each attempt of an agent step is a new wait; so is a step that was paused and
   resumed. Inherited: D10 (lines 105-106). Code: `SlotWaitService._claim` starts each wait with `NEW_PLACE` and gives
   the place up in its `finally` (`unlit/modules/workflow/application/services/slot_wait.py`).
2. A step that does not take its turn (a frozen run, a run at its own project ceiling, a run with a lower limit) is
   passed: a step behind it is refused for the line at most two asks for each place ahead, twelve at most; the count
   starts again whenever a place ahead leaves the line. Inherited: L4 (line 30), D4 (lines 67-71). Code:
   `LINE_PATIENCE = 2`, `LINE_PATIENCE_MAX = 12`, `slot_verdict` (`.../resources/application/logic/slot_grant.py`);
   `LineService.standing` sets the count to 0 when the number ahead falls, `LineService.refused` sets it to 0 for any
   reason but `line` (`.../resources/application/services/line_service.py`). The README may say "asks in a row" and
   "about 10 seconds per place ahead, a minute at most" (asks are 5 s apart), but must not promise a time bound: L4
   bounds asks, not time.
3. A killed run loses its places at once: they are not counted from the next ask on. Inherited: L5 (line 31). A frozen
   run is not killed; its places still count, which is why rule 2 exists.
4. The line never lets a step start that the limit, the memory check or the project ceiling would refuse. Inherited:
   L2 (line 28), D3 (lines 63-65). Code: `slot_verdict` checks `limit`, `memory`, `project ceiling`, then `line`.
5. When the line cannot be used, the order is lost and nothing else: the claim is decided as if there were no line,
   and the waiting text ends in `; line fault: <error>`. Inherited: L3 (line 29), L14 (line 40), D12 (lines 113-116).
   Code: `GovernorService` builds `f"{reason}; line fault: {fault}"` only for a claim that names a place
   (`.../resources/application/services/governor_service.py`). Example text to use, from D12:
   `waiting for a gate slot: 1 running, limit 1 (limit; line fault: [Errno 28] No space left on device: '...')`.
6. A profile ceiling (`agents_max`, `gates_max`) makes steps of other runs and projects yield to the waiters held at
   that ceiling: up to two asks per capped place before each start, twelve at most, even when slots are free.
   Inherited: D5 (lines 78-80), risk 3 (lines 470-475).

#### 2.3 The switch

One short paragraph or the last sentences of "**The line.**" (writer's choice; if a paragraph, its bold lead is
"**After an upgrade.**"):

- A run started on an older build keeps the old rule until its process ends. Let it end, or `unlit pause` and
  `unlit resume` it. No data is migrated. Inherited: D13 (line 118), section 7 (lines 439-440).
- The limits hold across builds. While old runs wait beside a frozen or capped first in line, new waiters can stay
  behind until the old runs end; the way out is to end the stuck run or pause and resume the old ones. Inherited:
  section 7 (lines 430-438), risk 7 (line 481).

### 3. Must not change

- Every other sentence and section of `README.md`. The existing sentences of "**Only new starts are withheld.**" stay.
- `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`: not touched (its two notes on the line are
  on the branch `docs/slot-line-spec`, not in this card).
- Code, tests, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, the version, the
  release notes.

### 4. Writing rules

- Describe what the code does, as read in the four code files above and their tests, not what the design promises.
- Plain English: short sentences, active voice, one word for one thing ("place", "line", "ask", "waiting text").
- A line is at most 120 characters, as the rest of the README.
- No at sign before a name.
- The reasons are written in backticks as the code spells them: `limit`, `memory`, `project ceiling`, `line`, `busy`.
- Do not show the place in `unlit status`: it is not shown (D9, lines 101-103); the README must not imply it is.

### 5. Stop conditions

- A sentence of the section would be false for the code as built: stop and report it. The explore step and this
  author checked each claim of section 2 against the code; none was false.
- The change passes 350 lines by `git diff -M --numstat` (plans and specs not counted): stop and say where it splits.

### 6. Tests

No test is added or changed. Proof is by the gates and by review:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q -n 4` stays green | whole suite (verify step) | every gate stays green; no test reads this prose |
| `uv run ruff check`, `uv run xarch check --strict` green | lint | nothing in `unlit/` or `tests/` changes |
| `git diff --stat` shows only `README.md` (and the spec and plan) | review | the card's scope |
| `git diff README.md` touches only lines below `## Resources` | review | "Must not change" |
| `awk 'length > 120' README.md` prints nothing new | review | the line rule |
| each sentence of 2.1 to 2.3 maps to a line of the four code files | review | "describe what the code does" |

### 7. Out of scope

- Every other file, the version, the release notes.
- The two notes in the M08 design (they live on `docs/slot-line-spec`).
- Showing the place in `unlit status` (D9) and any change to the waiting text's format: those are code.
- Sibling cards 1.1 to 2.2 built the line; this card only documents it.

### 8. Handoff to the planner

One task, no code blocks of Python. The plan follows the writing-plans format with one task: edit the section, check
the line lengths and the diff scope, run `uv run ruff check` and `uv run xarch check --strict` (no test in a step; the
verify step runs the suite), commit `README.md` with a `docs:` message and the `Plan-Hash` trailer. The plan gives the
full Markdown to insert, not a description of it.

---

## Code facts the text rests on

Each sentence of the new text maps to one of these (read on 2026-12-30 in this worktree):

- `unlit/modules/workflow/application/services/slot_wait.py`: a wait starts with `place = NEW_PLACE` (line 64), names
  `answer.place` at every later ask (lines 67-68), and gives the place up in its `finally` (lines 91-93). So the place
  is per wait: per attempt, and new again after a pause and resume.
- `unlit/modules/resources/application/logic/slot_grant.py`: `LINE_PATIENCE = 2`, `LINE_PATIENCE_MAX = 12`;
  `slot_verdict` answers the first that holds of `limit`, `memory`, `project ceiling`, then `line` while
  `passes < min(2 * ahead, 12)`. `passes` never lifts the first three.
- `unlit/modules/resources/application/services/line_service.py`: `standing` sets `passes` to 0 when the number ahead
  falls; `refused` adds 1 for `"line"` and sets 0 for any other reason.
- `unlit/modules/resources/adapters/flock_slot_line.py`: a ticket is a file held by `flock`; the kernel drops the lock
  when its holder dies, and `ahead` does not count a ticket whose lock it can take. So a killed run's places stop
  counting at the next ask; a frozen (alive) process keeps them.
- `unlit/modules/resources/application/services/governor_service.py` line 164: the reason of a withheld claim that names
  a place, while the line has a fault, is `f"{reason}; line fault: {fault}"`; the line counts the plain reason.

---

### Task 1: The README section on the order of waiting steps

**Files:**
- Modify: `README.md` (section `## Resources`: the paragraph "**Only new starts are withheld.**", and a new block after
  the paragraph "**The limit.**")
- Test: none (no test reads this prose; the verify step runs the suite)

**Interfaces:**
- Consumes: nothing.
- Produces: nothing a later task uses.

- [ ] **Step 1: Add two sentences to "Only new starts are withheld."**

In `README.md`, find the paragraph that starts with `**Only new starts are withheld.**` (below `## Resources`). Replace
exactly this one line:

```markdown
`waiting for a <class> slot: <n> running, limit <limit> (<reason>)`. It asks again every 5 seconds. `unlit pause` or
```

with these four lines:

```markdown
`waiting for a <class> slot: <n> running, limit <limit> (<reason>)`. It asks again every 5 seconds. A step that was
refused keeps its place. A step refused later does not start before it, whatever its project or run, unless the
earlier step does not take its turn (see "**The line.**"). The reason `line` means: this step could start, and an
earlier step is ahead. `unlit pause` or
```

The line before it (the one ending in "with the detail") and the line after it (the one starting with
"`unlit cancel` ends the wait") stay as they are. The whole paragraph then reads:

```markdown
**Only new starts are withheld.** A running step is never killed, paused or slowed. A step that waits for a slot shows
in `unlit status` as its phase `started`, with the detail
`waiting for a <class> slot: <n> running, limit <limit> (<reason>)`. It asks again every 5 seconds. A step that was
refused keeps its place. A step refused later does not start before it, whatever its project or run, unless the
earlier step does not take its turn (see "**The line.**"). The reason `line` means: this step could start, and an
earlier step is ahead. `unlit pause` or
`unlit cancel` ends the wait, and the step runs on resume. The verification of a merged base or of the integrated
branch also asks again every 5 seconds, but shows no detail in `unlit status` while it waits for its `gate` slot.
```

- [ ] **Step 2: Insert "The line." and "After an upgrade." after "The limit."**

Find the paragraph that starts with `**The limit.**`. It ends with the line
`` `gate` limit only. The limit never passes the class's ceiling. In `fixed` mode the limit is the ceiling. ``
and is followed by one empty line and then the paragraph that starts with `**The machine file.**`.

Between the empty line after "**The limit.**" and the line `**The machine file.** ...`, insert this block exactly
(it ends with one empty line, so one empty line separates it from "**The machine file.**"):

````markdown
**The line.** Each class has one line for the whole machine. A step takes a place in it at its first refusal and
names the same place at every later ask. The place is per step, not per run. Each attempt of an agent step is a new
wait with a new place; so is a step that was paused and resumed. A wait gives its place up when it ends, however it
ends.

The line never lets a step start that the limit, the memory check or the project ceiling would refuse. The reasons
are checked in the order `limit`, `memory`, `project ceiling`, `line`, and the first that holds is the answer.

A killed run loses its places at once: they are not counted from the next ask on. A frozen run is not killed, and its
places still count. So a step that does not take its turn (a frozen run, a run at its own project ceiling, a run with
a lower limit) is passed. A step behind it is refused for the line at most two asks in a row for each place ahead,
and twelve at most. With asks 5 seconds apart, that is about 10 seconds per place ahead, a minute at most; the bound
is in asks, not in time. The count starts again whenever a place ahead leaves the line, and after any refusal for a
reason other than `line`.

A profile ceiling (`agents_max`, `gates_max`) works the same way. A step held at its run's ceiling keeps its place, so
steps of other runs and projects yield to it: up to two asks per capped place before each start, twelve at most, even
when slots are free.

When the line cannot be used, the order is lost and nothing else. The claim is decided as if there were no line, and
the waiting text ends in `; line fault: <error>`:

```text
waiting for a gate slot: 1 running, limit 1 (limit; line fault: [Errno 28] No space left on device: '...')
```

**After an upgrade.** A run started on an older build keeps the old rule until its process ends. Let it end, or
`unlit pause` and `unlit resume` it. No data is migrated. The limits hold across builds. But while old runs wait
beside a frozen or capped first in line, new waiters can stay behind until the old runs end. The way out is to end
the stuck run, or to pause and resume the old ones.

````

Do not touch any other line of `README.md`.

- [ ] **Step 3: Check the line lengths, the scope and the content**

Run: `git diff README.md | grep '^+[^+]' | awk 'length > 121'`
Expected: no output. (Each added line is at most 120 characters; the leading `+` makes 121. Older lines of the README
that are already longer are not touched and not counted.)

Run: `git diff --stat`
Expected: only `README.md` changed (about 40 lines added, 1 removed).

Run: `git diff -U0 README.md | grep '^@@'`
Expected: every hunk starts below the line of `## Resources` (`grep -n '^## Resources' README.md` gives it, about
1323).

Run: `git diff -M --numstat -- README.md`
Expected: well under 350 added plus removed lines.

Run each of these; each must print at least one line (the Review Focus checks):

```bash
grep -n 'A killed run loses its places at once' README.md
grep -n 'the order is lost and nothing else' README.md
grep -n 'A profile ceiling (`agents_max`, `gates_max`) works the same way' README.md
grep -n '^\*\*After an upgrade.\*\*' README.md
grep -n 'The reason `line` means' README.md
```

Run: `git diff README.md | grep '^+' | grep -n '@\|place.*unlit status\|unlit status.*place'`
Expected: no output (no at sign; nothing says the place shows in `unlit status`).

- [ ] **Step 4: Run the lint gates**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exits 0 with no finding.

Do not run the test suite in this step; the verify step runs `uv run pytest -q -n 4`.

- [ ] **Step 5: Commit**

Read the `Plan-Hash` trailer from the commit that added this plan:

```bash
git log -1 --format=%B -- docs/superpowers/plans/3-1-docs-the-readme-on-c9ef0e9e.md | grep '^Plan-Hash:'
```

Then commit with that exact trailer line in place of `Plan-Hash: <hash>`:

```bash
git add README.md
git commit -m "docs: the README says who goes first when steps wait for a slot

Plan-Hash: <hash>"
```

Expected: one commit that changes only `README.md`.

---

## Self-review

- Spec 2.1: both sentences are in Step 1, after "It asks again every 5 seconds", all existing sentences kept.
- Spec 2.2 items 1-6: item 1 (place per step, per attempt, per resume) and item 4 (never lets a step start the others
  refuse) open "**The line.**"; items 2 and 3 are its third paragraph; item 6 its fourth; item 5 its fifth with the D12
  example.
- Spec 2.3: "**After an upgrade.**" in Step 2, both bullets.
- Spec 3 and 4: Step 3 checks scope, line length, no at sign, no place in `unlit status`; reasons are in backticks.
- Spec 5: Step 3 checks the 350 lines; each sentence was checked against the code facts above, none false.
- Spec 6 and 8: one task, no Python, lint gates in Step 4, the suite left to the verify step, a `docs:` commit with the
  `Plan-Hash` trailer.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 1da9a238 -->
