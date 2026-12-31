# 3.1 docs: the README on the order of waiting steps (plan card 13)

Card `c9ef0e9e`. Kind: docs. Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec`; read it with
`git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`.
Line numbers below are of that file.

## 1. Goal

A person who sees a step wait for a slot finds in `README.md`, section `## Resources`, who goes first and why.

## 2. What changes

Only `README.md`, and in it only the section that starts at the heading `## Resources` (today at about line 1323; it
runs to the end of the file). Find each paragraph by its bold first words, not by a line number. About 30 lines of
Markdown are added or changed. No code, no test, no other file.

### 2.1 The paragraph "**Only new starts are withheld.**"

Keep every sentence it has now. Add, after the sentence on the waiting text and before "It asks again every 5 seconds"
or right after it (writer's choice, the text must read in order):

- A step that was refused keeps its place. A step refused later does not start before it, whatever its project or
  run, unless the earlier step does not take its turn (see "**The line.**"). Inherited: L1 (design line 27).
- The reason `line` means: this step could start, and an earlier step is ahead. Inherited: L11 (line 37), D2 (line 53).

### 2.2 A new paragraph "**The line.**", right after "**The limit.**" and before "**The machine file.**"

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

### 2.3 The switch

One short paragraph or the last sentences of "**The line.**" (writer's choice; if a paragraph, its bold lead is
"**After an upgrade.**"):

- A run started on an older build keeps the old rule until its process ends. Let it end, or `unlit pause` and
  `unlit resume` it. No data is migrated. Inherited: D13 (line 118), section 7 (lines 439-440).
- The limits hold across builds. While old runs wait beside a frozen or capped first in line, new waiters can stay
  behind until the old runs end; the way out is to end the stuck run or pause and resume the old ones. Inherited:
  section 7 (lines 430-438), risk 7 (line 481).

## 3. Must not change

- Every other sentence and section of `README.md`. The existing sentences of "**Only new starts are withheld.**" stay.
- `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`: not touched (its two notes on the line are
  on the branch `docs/slot-line-spec`, not in this card).
- Code, tests, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, the version, the
  release notes.

## 4. Writing rules

- Describe what the code does, as read in the four code files above and their tests, not what the design promises.
- Plain English: short sentences, active voice, one word for one thing ("place", "line", "ask", "waiting text").
- A line is at most 120 characters, as the rest of the README.
- No at sign before a name.
- The reasons are written in backticks as the code spells them: `limit`, `memory`, `project ceiling`, `line`, `busy`.
- Do not show the place in `unlit status`: it is not shown (D9, lines 101-103); the README must not imply it is.

## 5. Stop conditions

- A sentence of the section would be false for the code as built: stop and report it. The explore step and this
  author checked each claim of section 2 against the code; none was false.
- The change passes 350 lines by `git diff -M --numstat` (plans and specs not counted): stop and say where it splits.

## 6. Tests

No test is added or changed. Proof is by the gates and by review:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q -n 4` stays green | whole suite (verify step) | every gate stays green; no test reads this prose |
| `uv run ruff check`, `uv run xarch check --strict` green | lint | nothing in `unlit/` or `tests/` changes |
| `git diff --stat` shows only `README.md` (and the spec and plan) | review | the card's scope |
| `git diff README.md` touches only lines below `## Resources` | review | "Must not change" |
| `awk 'length > 120' README.md` prints nothing new | review | the line rule |
| each sentence of 2.1 to 2.3 maps to a line of the four code files | review | "describe what the code does" |

## 7. Out of scope

- Every other file, the version, the release notes.
- The two notes in the M08 design (they live on `docs/slot-line-spec`).
- Showing the place in `unlit status` (D9) and any change to the waiting text's format: those are code.
- Sibling cards 1.1 to 2.2 built the line; this card only documents it.

## 8. Handoff to the planner

One task, no code blocks of Python. The plan follows the writing-plans format with one task: edit the section, check
the line lengths and the diff scope, run `uv run ruff check` and `uv run xarch check --strict` (no test in a step; the
verify step runs the suite), commit `README.md` with a `docs:` message and the `Plan-Hash` trailer. The plan gives the
full Markdown to insert, not a description of it.
