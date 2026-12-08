# 05.2.3.1 docs: the card run's refusal and the check command — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `README.md`'s part `## Runs` in line with the code: a card run's shape refusal, and the new `unlit check`
command.

**Architecture:** Documentation only. One file, `README.md`, changes, and only from its line `## Runs` (l. 207) to the
end (l. 304). Every sentence is taken from the code and the tests named in the spec's section 2; nothing under `unlit/`
or `tests/` changes.

**Tech Stack:** Markdown; the gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/05-2-3-1-docs-the-card-882f525c.md` (prepended in full below, under "The spec").

## Global Constraints

- Only `README.md`, part `## Runs` (l. 207 to the end); no code, no test, no help text, no other doc.
- The README is written from the code and its tests, not from the design spec; where they differ, the code wins and
  the report names the difference.
- `tests/scenario/` untouched; no `#` comments in `unlit/` or `tests/` (none are touched).
- Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green.
- Style: prose wrapped at about 120 columns, bold lead-ins, `bash` fences for commands, plain fences for output.
- Out of scope: a `--story`/`--card` form of `check`, a structured problem list, a resumed card run judged, `unlit
  prompt`, the usage guide, the roadmap, the skill, the `ShapeCheckService` docstring fix.

## Review Focus

Documentation has no behaviour to test; these are the misreadings a reader would act on, each pinned by a check step in
Task 1 (Step 9) that compares the README text against the code or test that is its source:

1. A reader gives a root card to `run --card` and expects `CardShapeError`; the code raises `ParentlessCardError`
   (`card_preflight_service.py` l. 70-74). The README must say so.
2. A reader runs `run --card <story> --dry-run` and expects the shape text; the dry-run refusal comes first
   (`controller.py` `_previewed`). The README must keep "A `--card` dry run is refused for its own reason".
3. A reader runs `unlit check` with no name and expects a finished milestone to be judged; with no name only open
   milestones are judged (`board_levels` → `milestone_is_open`); by name it is judged whatever its status
   (`find_milestone`).
4. A reader expects `check` to stop at the first misshapen milestone like a board dry run; it collects every one, one
   line each (`shape_check_service.py`; `test_a_check_with_no_name_names_every_misshapen_open_milestone`), but a cycle
   is refused at once and wins.
5. A reader expects `check` to judge a branch prefix, a claim or `MilestoneBlockersError`; it does not.

---

## The spec

### 05.2.3.1 docs: the card run's refusal and the check command

Card `882f525c`, the one subtask of story S3 ("The docs", card `d627261c`) of milestone M05.2. Parent design:
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited as "design §n (l. a-b)". Plan:
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, part "05.2.3.1" (l. 136-145).

This card changes one file, `README.md`, and only its part `## Runs` (l. 207 to the end, l. 304). It adds no code, no
test, no help text and no other doc. Every sentence it writes is taken from the code and the tests named below, not
from the design spec (design §7, l. 268; plan l. 145); where the two differ, the README says what the code does and the
card's report names the difference (section 6).

#### 1. Inherited constraints

| Constraint | Source |
|---|---|
| The README is written from the code and its tests, not from the spec | design §7 l. 268; plan l. 145; card |
| Only `README.md`, part `## Runs`; no code, no help text, no other doc | plan l. 140-145; card |
| `run --card` drives a subtask; a story or a card below a subtask is refused with `CardShapeError`, two texts each on one line | design §3.1-3.2 (l. 42-70) |
| The refusal comes before anything is claimed or written; `--card --dry-run` keeps its own refusal | design §3.3 (l. 72-94) |
| `unlit resume` of a card run is not judged | design §3.3 l. 92-93; §9 l. 304; §10 q. 2 |
| `unlit check [MILESTONE] [--repo-dir PATH] [--pretty]`; exit 0 pass, exit 3 refusal; the engine envelope | design §4.1 (l. 125-138) |
| What `check` judges (cycles, then the chain and depth rules), which milestones, what it does not judge, reads once and writes nothing | design §4.2 (l. 140-161) |
| Its answers and refusal kinds; several misshapen milestones joined by a newline | design §4.3 (l. 163-184) |
| The envelope, exits 0/1/3, `CardShapeError` unchanged; nothing new | design §5 (l. 215-225) |
| Out of scope: a `--story`/`--card` form of `check`, a structured problem list, a resumed card run judged, `unlit prompt`, the usage guide, the roadmap, the skill | design §9 (l. 301-308); card |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | `CLAUDE.md` "Gates"; card |
| `tests/scenario/` untouched; no `#` comments in `unlit/` or `tests/` (none are touched) | `CLAUDE.md` "Rules for every card"; card |

#### 2. Sources of truth (read before writing)

| What | Code | Test that pins it |
|---|---|---|
| Card run refusals, their order, their texts | `unlit/modules/runs/application/services/card_preflight_service.py` l. 68-97 | `tests/modules/runs/application/services/test_card_preflight_service.py` (l. ~113-124, ~262-295); `tests/acceptance/test_engine_commands.py` `test_a_card_run_of_a_story_is_refused_and_creates_nothing` |
| `ClosedCardError` statuses | `unlit/modules/runs/application/logic/card_status.py` `is_landed` (`merged`, `canceled`, `archived`) | the preflight tests |
| What `check` judges and refuses, in order | `unlit/modules/runs/application/services/shape_check_service.py` `check` | `tests/modules/runs/application/services/test_shape_check_service.py` |
| Refusal kinds through the controller | `unlit/modules/runs/application/controller.py` `check` (l. ~288-305) | `tests/modules/runs/application/test_check.py` |
| Command, argument, options, help line, rendering | `unlit/cli/commands/check.py` | `tests/cli/commands/test_check.py` |
| Pass and refusal envelopes on a real board | — | `tests/acceptance/test_check.py` (refusal equals the milestone dry run's; chained passes; no name names every misshapen open milestone; no open milestone gives `[]`) |
| Which milestone is open | `unlit/modules/runs/application/logic/milestone_is_open.py` | its unit test |

#### 3. Observable result: what `## Runs` says after the card

##### 3.1 `### The shape a run accepts` (l. 209-304)

1. **Intro (l. 211-215).** Still says a milestone, story or board run drives subtasks only and checks the shape before
   it starts. Adds, in one sentence or two, that a card run (`unlit run --card`) also drives a subtask only, and judges
   only the card's own level, read from its parent links (not the chain, not any status, not the card's children).
2. **"The milestone card's own status is not judged" (l. 245-247)** stays true as written; change it only if a
   sentence there reads as covering a card run.
3. **Table "Which runs check them" (l. 249-257).** The last row is split in two:
   - `unlit run --card`, a `--detach` run included | the card's level only: it must be a subtask (its parent's parent
     is a root card); a story (its parent is a root card) or a card below a subtask is refused with `CardShapeError`.
     The story's chain and its siblings are not judged.
   - `unlit resume` of a card run | not judged.
   No other row changes.
4. **The two texts**, right after the table or in the paragraph at l. 259-261, in a plain fence, each on one line,
   copied from `card_preflight_service.py` l. 83-94 with the placeholders of the existing README style:

   ```
   card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent
   card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again
   ```

   One sentence says that in the second text the parent named is the card's own parent and the word stays `subtask` at
   any depth.
5. **Paragraph l. 259-261.** "A `--card` dry run is refused for its own reason" stays. "A refusal comes before
   anything is claimed, written or started" now covers the card refusal too. The sentence "An earlier refusal (a
   cycle, a missing milestone or story) still wins" is kept for milestone, story and board runs, and a card run's own
   order is added as the code has it: an unknown card (`BoardError`), a card with no parent (`ParentlessCardError`), a
   `merged`, `canceled` or `archived` card (`ClosedCardError`) and an unknown parent or parent's parent (`BoardError`)
   win over the shape refusal; a live claim on the card (`ClaimedError`) and a misfit task branch (`CardBranchError`)
   lose to it. A card with no parent stays `ParentlessCardError`, not `CardShapeError`.
6. **"The refusal." (l. 263)** stays the milestone refusal; if it reads as covering every run, it says "a milestone,
   story or board run's refusal", so the card texts of item 4 are not contradicted.
7. **"Putting the board right"** gets one more bullet for the card texts: *is a story of milestone*: run it with
   `unlit run --story`, or move it under a story with `unlit update <card-id> --parent <story-id>`; *sits under
   subtask* already has its bullet and that bullet applies to a card run's refusal too (say so if the wording does not
   already cover it).
8. **Last paragraph (l. 303-304).** "only a run checks" is wrong now. It becomes: the board itself never refuses these
   shapes (`add`, `block`, `update` accept them); a run, or `unlit check`, does. `--dry-run` keeps its place as the way
   to see the plan.
9. No sentence of the section says or implies that a card run is not judged, except the `resume` row.

##### 3.2 New `### Checking a board` (after "Putting the board right", at the end of the file)

Contents, in this order, each fact as the code has it:

1. **The command**, in a `bash` fence:
   `unlit check [MILESTONE] [--repo-dir PATH] [--pretty]`, with the help line `Check that the board has the shape a
   run accepts, and plan nothing.`
   - `MILESTONE`: a milestone card's id, its exact title or a piece of its title that names one root only, resolved as
     `run --milestone` resolves it. A named milestone is judged whatever its own status.
   - Omitted: every open milestone, in the order a board run takes them. Open: the root card is not `done`, `merged`,
     `canceled` or `archived`, and some in-play card under it is not finished; so a milestone with no story, or whose
     work is all finished, is skipped.
   - `--repo-dir` (default `.`): the repository whose board is checked; `--pretty` indents the JSON.
2. **What it judges**, per milestone, the same order and texts as `run --milestone <it> --dry-run`: a cycle among the
   stories or among a story's subtasks (`CensusOrderError`), a cycle among the stories' blockers
   (`DependencyCycleError`), then the chain rule and the depth rule (`CardShapeError`). With no name, a cycle among the
   open milestones' blockers (`DependencyCycleError`) is refused before any milestone is judged. A cycle is refused at
   once and wins over every shape problem; shape problems are collected over every judged milestone, one milestone's
   whole message per line, in judged order (a JSON `\n` between them), so one milestone gives exactly the dry run's
   message.
3. **What it does not judge**: a branch prefix, a base branch, a claim, a milestone with two blockers to stack on
   (`MilestoneBlockersError`), a story's open blocker. Those are judged by a run or its dry run only.
4. **Other refusals**: the repository cannot be located (the store's kind, e.g. `RepoDirError`), the board cannot be
   read (`BoardError`), `MILESTONE` names no root or several (`MilestoneNotFoundError`).
5. **Writes nothing**: it reads the board once and records no run, takes no claim or lease, makes no branch or
   worktree, reads no git.
6. **A passing example**, exit 0. The board of the section's existing example with its four subtasks chained;
   `unlit check "Contract milestone"` prints, in a plain fence:
   `{"data":{"milestones":[{"milestone_id":"<milestone-id>","title":"Contract milestone"}]},"ok":true}`
   (shape pinned by `tests/acceptance/test_check.py::test_a_check_of_a_chained_milestone_passes`). One sentence: with
   no milestone open, `{"data":{"milestones":[]},"ok":true}`, exit 0
   (`test_a_check_of_a_board_with_no_open_milestone_passes`).
7. **A refused example**, exit 3. The same board unchained: `unlit check "Contract milestone"` prints exactly the line
   the section already shows for the dry run (README l. ~279), because a check's refusal equals the milestone dry run's
   (`test_a_check_of_an_unchained_milestone_prints_the_dry_runs_refusal_and_creates_nothing`). The README refers to
   that line rather than repeating it, or repeats it verbatim; it does not invent a new message. The stub text
   `card shape: two\nlines` of the CLI test is not used.
8. **Output form**: compact JSON, sorted keys, ASCII-only (each `—` of a message reads `\u2014`); `--pretty` indents; no
   `Error (type): message` text form; exit 0 or 3 (2 for a usage error).
9. **The fixes**: one sentence pointing to "Putting the board right" (`unlit block <id> --by <before>`, `unlit update
   <card-id> --parent <story-id>`, `unlit add --title T --parent <story-id>`), then `unlit check` again until it exits
   0.

Style: prose wrapped at about 120 columns, bold lead-ins inside the section as the rest of `## Runs` has, `bash` fences
for commands, plain fences for output.

#### 4. Error paths the text must not get wrong

- A root card given to `run --card` is `ParentlessCardError`, not `CardShapeError`.
- `run --card --dry-run` of a story is refused by the dry-run text, not by the shape text (it is refused before the
  board is read).
- `check` of a finished milestone by name is judged; with no name it is skipped.
- `check` refuses a cycle before any shape problem even when the shape problem is in an earlier milestone.
- `check` reports every misshapen open milestone, where a board dry run stops at the first.

#### 5. Tests

This card adds no test (card; plan l. 145): it changes no behaviour. What proves it:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q` green, unchanged count | all gate tiers | nothing under `unlit/` or `tests/` changes, so nothing may turn red; the architecture meta-tests of `tests/architecture/` still pass |
| `uv run ruff check`, `uv run xarch check --strict` green | lint / architecture | unchanged code |
| Each quoted text matches the test that pins it (section 2) | manual review, at plan execution | the README is documentation and has no test of its own; the pinning tests are the source, so the plan's steps copy from them and the reviewer compares |
| `git diff --stat` names `README.md` only, and only lines from l. 207 down | manual review | scope |

#### 6. Code vs design spec: differences the report names

The README follows the code in each:

1. Design §3.3 l. 79-80 says `ClosedCardError` is for a merged or canceled card; `is_landed` also refuses `archived`.
2. Design §3.3 ends the order at `ClaimedError` (l. 85); the code then refuses a misfit task branch
   (`CardBranchService.refuse_misfit`, `CardBranchError`) after the shape refusals.
3. `ShapeCheckService`'s class docstring says "the rules a card run refuses a misshapen milestone by"; a card run does
   not judge milestones, the milestone runs do. The README does not copy that wording; the code is not edited (no code
   change in this card), and the report names it as a follow-up.

#### 7. Out of scope

- Any change under `unlit/`, `tests/`, help texts, `docs/project/`, `docs/roadmap.html`, `AGENTS.md`, `CLAUDE.md`, or
  the README outside `## Runs`.
- The `ShapeCheckService` docstring fix (section 6, item 3).
- Documenting a `--story` or `--card` form of `check`, a structured problem list, a resumed card run judged, `unlit
  prompt`, the usage guide, the `setup-milestone` skill (design §8, §9).
- Sibling cards' work: the refusal itself (05.2.1.1), the service, use case and command (05.2.2.1-3), the deviations
  and help pins they wrote.

#### 8. For the planner

One task: edit `README.md` per section 3, then run the three gates. No TDD cycle applies (no behaviour); the plan's
steps are "read the sources of section 2", "edit 3.1", "add 3.2", "check each quoted text against its pinning test",
"run the gates", "commit `README.md` only".

---

### Task 1: Rewrite `## Runs` for the card refusal and add `### Checking a board`

**Files:**
- Modify: `README.md:207-304` (part `## Runs` only)
- Test: none added (no behaviour changes); the gates and the comparison of Step 9 prove it.

**Interfaces:**
- Consumes: the texts of `unlit/modules/runs/application/services/card_preflight_service.py` l. 68-97,
  `unlit/cli/commands/check.py`, `unlit/modules/runs/application/services/shape_check_service.py`,
  `unlit/modules/runs/application/controller.py` `check`, `unlit/modules/runs/application/logic/milestone_is_open.py`,
  `unlit/modules/runs/application/logic/card_status.py`.
- Produces: nothing code depends on.

Each edit below is an exact replacement: find the **Old** text in `README.md` (it occurs once) and replace it with the
**New** text. Use the Edit tool, not `sed`, because the texts hold backticks, quotes and `—`.

- [ ] **Step 1: Read the sources**

Read, in full: the spec `docs/superpowers/specs/05-2-3-1-docs-the-card-882f525c.md`; `README.md` l. 207-304;
`unlit/modules/runs/application/services/card_preflight_service.py` l. 40-100;
`unlit/modules/runs/application/logic/card_status.py`; `unlit/cli/commands/check.py`;
`unlit/modules/runs/application/services/shape_check_service.py`; `unlit/modules/runs/application/controller.py`
(search `def check`); `unlit/modules/runs/application/logic/milestone_is_open.py`;
`unlit/modules/runs/application/logic/board_levels.py`; `tests/acceptance/test_check.py`;
`tests/cli/commands/test_check.py`.

Run: `git diff --stat` — Expected: empty (only the untracked spec and plan exist).

- [ ] **Step 2: Intro — a card run drives a subtask and judges its level only (spec 3.1 item 1)**

Old:

```
per story. Before it starts, a run checks that the board has that shape, and refuses it otherwise. The checks only
refuse: a board of the right shape plans exactly as it would without them.
```

New:

```
per story. Before it starts, a run checks that the board has that shape, and refuses it otherwise. The checks only
refuse: a board of the right shape plans exactly as it would without them. A **card** run (`unlit run --card`) also
drives a subtask only, and judges only the card's own level, read from its parent links: not the chain, not any
status, not the card's children.
```

- [ ] **Step 3: The milestone status paragraph — keep it off card runs (spec 3.1 item 2)**

The words "a milestone, story or resumed run" read as covering a resumed card run, which judges nothing.

Old:

```
The milestone card's own status is not judged: a milestone, story or resumed run still judges the stories of a
`canceled` or `archived` milestone, while a board run skips such a milestone. A milestone with no story is not a
problem of these rules.
```

New:

```
The milestone card's own status is not judged: a milestone or story run, fresh or resumed, still judges the stories
of a `canceled` or `archived` milestone, while a board run skips such a milestone. A milestone with no story is not a
problem of these rules.
```

- [ ] **Step 4: The table's last row split in two, then the card texts (spec 3.1 items 3-4)**

Old:

```
| `unlit run --card`, and `unlit resume` of a card run | not judged |
```

New:

````
| `unlit run --card`, a `--detach` run included | the card's level only: it must be a subtask (its parent's parent is a root card); a story (its parent is a root card) or a card below a subtask is refused with `CardShapeError`. The story's chain and its siblings are not judged |
| `unlit resume` of a card run | not judged |

A card run's refusal is one of two texts, each on one line:

```
card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent
card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again
```

In the second, the parent named is the card's own parent, and the word stays `subtask` at any depth.
````

(The outer four-backtick fence is only this plan's quoting; the README gets the inner text: two table rows, a blank
line, the sentence, a blank line, a plain ` ``` ` fence holding the two lines, a blank line, the last sentence.)

- [ ] **Step 5: The refusal-order paragraph (spec 3.1 item 5)**

Old:

```
A `--card` dry run is refused for its own reason (`a dry run previews a milestone, a story or the board and does not
apply to a card`). A refusal comes before anything is claimed, written or started: no run is recorded, no branch or
worktree is made, no harness starts. An earlier refusal (a cycle, a missing milestone or story) still wins.
```

New:

```
A `--card` dry run is refused for its own reason (`a dry run previews a milestone, a story or the board and does not
apply to a card`). A refusal, a card run's included, comes before anything is claimed, written or started: no run is
recorded, no branch or worktree is made, no harness starts. For a milestone, story or board run, an earlier refusal
(a cycle, a missing milestone or story) still wins. A card run refuses in this order: an unknown card (`BoardError`),
a card with no parent (`ParentlessCardError`, never `CardShapeError`), a `merged`, `canceled` or `archived` card
(`ClosedCardError`), an unknown parent or parent's parent (`BoardError`), then the two shape texts above, then a
live claim on the card (`ClaimedError`) and a task branch that does not fit its base (`CardBranchError`).
```

- [ ] **Step 6: "The refusal." names the runs it covers (spec 3.1 item 6)**

Old:

```
**The refusal.** One message holds every problem of the milestone: story by story in the board's order, each story's
depth problems before its chain problems:
```

New:

```
**The refusal.** A milestone, story or board run's refusal is one message holding every problem of the milestone:
story by story in the board's order, each story's depth problems before its chain problems:
```

- [ ] **Step 7: "Putting the board right" — the card texts' bullet, and the closing paragraph (spec 3.1 items 7-8)**

Old:

```
- *sits under subtask*: move the card up to its story with `unlit update <card-id> --parent <story-id>`, then chain it
  where it belongs; or cancel it.

Then `--dry-run` shows the plan (exit 0) or the next refusal. The board itself never refuses these shapes: `add`,
`block` and `update` accept them, and only a run checks.
```

New:

```
- *sits under subtask*, from any run, `run --card` included: move the card up to its story with `unlit update
  <card-id> --parent <story-id>`, then chain it where it belongs; or cancel it.
- *is a story of milestone*, from `run --card`: run it with `unlit run --story`, or move it under a story with
  `unlit update <card-id> --parent <story-id>`.

Then `--dry-run` shows the plan (exit 0) or the next refusal. The board itself never refuses these shapes: `add`,
`block` and `update` accept them; a run, or `unlit check`, does.
```

- [ ] **Step 8: Append `### Checking a board` at the end of the file (spec 3.2)**

Append after the paragraph Step 7 wrote (a blank line, then the following, ending in a newline):

````
### Checking a board

```bash
unlit check [MILESTONE] [--repo-dir PATH] [--pretty]
```

Check that the board has the shape a run accepts, and plan nothing.

- `MILESTONE`: a milestone card's id, its exact title, or a piece of its title that names one root only, resolved as
  `run --milestone` resolves it. A named milestone is judged whatever its own status.
- Omitted: every open milestone, in the order a board run takes them. A milestone is open when its root card is not
  `done`, `merged`, `canceled` or `archived` and some in-play card under it is not finished; a milestone with no story,
  or whose work is all finished, is skipped.
- `--repo-dir` (default `.`): the repository whose board is checked. `--pretty` indents the JSON.

**What it judges.** Each milestone in the order and with the texts of `run --milestone <it> --dry-run`: a cycle among
the stories or among a story's subtasks (`CensusOrderError`), a cycle among the stories' blockers
(`DependencyCycleError`), then the chain rule and the depth rule (`CardShapeError`). With no name, a cycle among the
open milestones' blockers (`DependencyCycleError`) is refused before any milestone is judged. A cycle is refused at
once and wins over every shape problem, even one in a milestone judged before it. Shape problems are collected over
every judged milestone, where a board dry run stops at the first: one milestone's whole message per line, in judged
order (a `\n` in the JSON between them), so one milestone gives exactly its dry run's message.

**What it does not judge.** A branch prefix, a base branch, a claim, a milestone with two blockers to stack on
(`MilestoneBlockersError`), a story's open blocker: a run or its dry run judges those.

**Other refusals.** A repository that cannot be located (the store's kind, such as `RepoDirError`), a board that
cannot be read (`BoardError`), and a `MILESTONE` that names no root or several (`MilestoneNotFoundError`).

**It writes nothing.** It reads the board once, and records no run, takes no claim or lease, makes no branch or
worktree and reads no git.

With the four subtasks of "Contract milestone" above chained,

```bash
unlit check "Contract milestone"
```

prints one line and exits 0:

```
{"data":{"milestones":[{"milestone_id":"<milestone-id>","title":"Contract milestone"}]},"ok":true}
```

With no milestone open, `unlit check` prints `{"data":{"milestones":[]},"ok":true}` and exits 0. With the subtasks
unchained, `unlit check "Contract milestone"` prints exactly the line the dry run above prints, and exits 3: a check's
refusal is the milestone dry run's.

The output is compact JSON with sorted keys, written ASCII-only (each `—` of a message reads `\u2014`); `--pretty`
indents it, and there is no `Error (type): message` text form. It exits 0 when the board passes, 3 when it is refused,
and 2 for a usage error.

To fix a refusal, put the board right as "Putting the board right" shows (`unlit block <id> --by <before>`, `unlit
update <card-id> --parent <story-id>`, `unlit add --title T --parent <story-id>`), then run `unlit check` again until
it exits 0.
````

(Again the outer four-backtick fence is only this plan's quoting.)

- [ ] **Step 9: Compare every quoted text and fact with its source**

Run each and confirm the README matches it word for word:

```bash
grep -n 'card shape: card' unlit/modules/runs/application/services/card_preflight_service.py
grep -n 'card shape: card' README.md
grep -n 'LANDED_STATUSES' unlit/modules/runs/application/logic/card_status.py
grep -n '"""Check that' unlit/cli/commands/check.py
grep -n 'Check that the board has the shape a run accepts, and plan nothing.' README.md
grep -n 'dry run previews' unlit/modules/runs/application/controller.py README.md
grep -n 'milestones' tests/acceptance/test_check.py
grep -n 'only a run checks\|resumed run still' README.md
```

Expected:
- The two `card shape: card` texts of `card_preflight_service.py` (l. 83-94, joined across their string pieces) equal
  the two README lines with `{card.title}` → `<title>`, `{card.id}` → `<id>`, `{parent.title}` → `<parent title>`,
  `{parent.id}` → `<parent id>`.
- `LANDED_STATUSES` is `merged` plus `canceled`, `archived` (the README's `ClosedCardError` list).
- The help line is identical in `check.py` and the README.
- The dry-run text is identical in the controller and the README.
- The passing envelopes match `test_a_check_of_a_chained_milestone_passes` and
  `test_a_check_of_a_board_with_no_open_milestone_passes`.
- The last grep prints nothing.

Review Focus checks, each confirmed by reading the README's new text:
1. "a card with no parent (`ParentlessCardError`, never `CardShapeError`)" is present (Step 5).
2. "A `--card` dry run is refused for its own reason" is still present (Step 5).
3. "A named milestone is judged whatever its own status" and "Omitted: every open milestone" are present (Step 8).
4. "where a board dry run stops at the first" and "A cycle is refused at once and wins" are present (Step 8).
5. "**What it does not judge.**" lists the branch prefix, base branch, claim, `MilestoneBlockersError`, open blocker.

Also confirm no sentence of `## Runs` other than the `unlit resume` row says a card run is not judged:

```bash
sed -n '/^## Runs/,$p' README.md | grep -n 'not judged'
```

Expected: the hits are the milestone-status sentence ("own status is not judged"), the story-run row ("its sibling
stories are not judged"), the card row ("The story's chain and its siblings are not judged"), the `unlit resume` row
and nothing that says a card run is not judged.

- [ ] **Step 10: Check the scope**

Run: `git diff --stat` and `git diff -U0 README.md | grep '^@@'`
Expected: `README.md` only; every hunk header starts at line 207 or later.

- [ ] **Step 11: Run the gates**

Run:

```bash
timeout 1200 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green; the pytest count equals the count before the card (nothing under `unlit/` or `tests/` changed).

- [ ] **Step 12: Commit**

```bash
git add README.md
git commit -m "docs: README covers the card run's shape refusal and unlit check" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(If the run's hooks require a `Plan-Hash` trailer on hand commits, add the one the workflow gives.)

In the card's report, name the spec's section 6 differences: `ClosedCardError` also refuses `archived` (code
`is_landed`), the card run refuses a misfit task branch (`CardBranchError`) after the shape refusals, and the
`ShapeCheckService` class docstring wrongly says "the rules a card run refuses a misshapen milestone by" (follow-up,
not edited here).

---

## Self-review

- Spec 3.1 items 1-9 → Steps 2, 3, 4 (items 3-4), 5, 6, 7 (items 7-8), 9 (item 9 check). Spec 3.2 items 1-9 → Step 8.
  Spec 4 (error paths) → Review Focus 1-4 and Step 9. Spec 5 → Steps 9-11. Spec 6 → Step 12 report.
- No placeholders: every edit carries its exact old and new text.
- Names match the code: `ParentlessCardError`, `ClosedCardError`, `CardShapeError`, `ClaimedError`, `CardBranchError`,
  `BoardError`, `CensusOrderError`, `DependencyCycleError`, `MilestoneNotFoundError`, `MilestoneBlockersError`,
  `RepoDirError`.
<!-- task-pipeline: validated -->
