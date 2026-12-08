# 05.2.3.1 docs: the card run's refusal and the check command

Card `882f525c`, the one subtask of story S3 ("The docs", card `d627261c`) of milestone M05.2. Parent design:
`docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md`, cited as "design §n (l. a-b)". Plan:
`docs/superpowers/plans/2026-12-08-phase-05-card-rules.md`, part "05.2.3.1" (l. 136-145).

This card changes one file, `README.md`, and only its part `## Runs` (l. 207 to the end, l. 304). It adds no code, no
test, no help text and no other doc. Every sentence it writes is taken from the code and the tests named below, not
from the design spec (design §7, l. 268; plan l. 145); where the two differ, the README says what the code does and the
card's report names the difference (section 6).

## 1. Inherited constraints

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

## 2. Sources of truth (read before writing)

| What | Code | Test that pins it |
|---|---|---|
| Card run refusals, their order, their texts | `unlit/modules/runs/application/services/card_preflight_service.py` l. 68-97 | `tests/modules/runs/application/services/test_card_preflight_service.py` (l. ~113-124, ~262-295); `tests/acceptance/test_engine_commands.py` `test_a_card_run_of_a_story_is_refused_and_creates_nothing` |
| `ClosedCardError` statuses | `unlit/modules/runs/application/logic/card_status.py` `is_landed` (`merged`, `canceled`, `archived`) | the preflight tests |
| What `check` judges and refuses, in order | `unlit/modules/runs/application/services/shape_check_service.py` `check` | `tests/modules/runs/application/services/test_shape_check_service.py` |
| Refusal kinds through the controller | `unlit/modules/runs/application/controller.py` `check` (l. ~288-305) | `tests/modules/runs/application/test_check.py` |
| Command, argument, options, help line, rendering | `unlit/cli/commands/check.py` | `tests/cli/commands/test_check.py` |
| Pass and refusal envelopes on a real board | — | `tests/acceptance/test_check.py` (refusal equals the milestone dry run's; chained passes; no name names every misshapen open milestone; no open milestone gives `[]`) |
| Which milestone is open | `unlit/modules/runs/application/logic/milestone_is_open.py` | its unit test |

## 3. Observable result: what `## Runs` says after the card

### 3.1 `### The shape a run accepts` (l. 209-304)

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

### 3.2 New `### Checking a board` (after "Putting the board right", at the end of the file)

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

## 4. Error paths the text must not get wrong

- A root card given to `run --card` is `ParentlessCardError`, not `CardShapeError`.
- `run --card --dry-run` of a story is refused by the dry-run text, not by the shape text (it is refused before the
  board is read).
- `check` of a finished milestone by name is judged; with no name it is skipped.
- `check` refuses a cycle before any shape problem even when the shape problem is in an earlier milestone.
- `check` reports every misshapen open milestone, where a board dry run stops at the first.

## 5. Tests

This card adds no test (card; plan l. 145): it changes no behaviour. What proves it:

| Check | Tier | Why |
|---|---|---|
| `uv run pytest -q` green, unchanged count | all gate tiers | nothing under `unlit/` or `tests/` changes, so nothing may turn red; the architecture meta-tests of `tests/architecture/` still pass |
| `uv run ruff check`, `uv run xarch check --strict` green | lint / architecture | unchanged code |
| Each quoted text matches the test that pins it (section 2) | manual review, at plan execution | the README is documentation and has no test of its own; the pinning tests are the source, so the plan's steps copy from them and the reviewer compares |
| `git diff --stat` names `README.md` only, and only lines from l. 207 down | manual review | scope |

## 6. Code vs design spec: differences the report names

The README follows the code in each:

1. Design §3.3 l. 79-80 says `ClosedCardError` is for a merged or canceled card; `is_landed` also refuses `archived`.
2. Design §3.3 ends the order at `ClaimedError` (l. 85); the code then refuses a misfit task branch
   (`CardBranchService.refuse_misfit`, `CardBranchError`) after the shape refusals.
3. `ShapeCheckService`'s class docstring says "the rules a card run refuses a misshapen milestone by"; a card run does
   not judge milestones, the milestone runs do. The README does not copy that wording; the code is not edited (no code
   change in this card), and the report names it as a follow-up.

## 7. Out of scope

- Any change under `unlit/`, `tests/`, help texts, `docs/project/`, `docs/roadmap.html`, `AGENTS.md`, `CLAUDE.md`, or
  the README outside `## Runs`.
- The `ShapeCheckService` docstring fix (section 6, item 3).
- Documenting a `--story` or `--card` form of `check`, a structured problem list, a resumed card run judged, `unlit
  prompt`, the usage guide, the `setup-milestone` skill (design §8, §9).
- Sibling cards' work: the refusal itself (05.2.1.1), the service, use case and command (05.2.2.1-3), the deviations
  and help pins they wrote.

## 8. For the planner

One task: edit `README.md` per section 3, then run the three gates. No TDD cycle applies (no behaviour); the plan's
steps are "read the sources of section 2", "edit 3.1", "add 3.2", "check each quoted text against its pinning test",
"run the gates", "commit `README.md` only".
