# M05.1: card-shape rules a run checks before it starts

Status: written by the design session (Fable) on 2026-12-07, against `dev` at `1cd55e4` (milestone 5 landed). It is the
cut of roadmap item 5.1 that section 5 of `2026-12-07-phase-04-parity-run-design.md` recommends, approved by the
maintainer the same day, and the milestone `unlit` builds itself as its first real run. Every claim about today's code
was read in the code; the ones marked *tried* were also run (a prototype of the two rules wired at the four places of
section 4, then removed; trials on a board in a temporary data folder).

## 1. What it delivers

`unlit run` refuses a milestone whose cards have a shape the engine would plan wrongly, before it writes, claims or
starts anything, and `--dry-run` prints the same refusal. Two rules, no more:

- **The chain rule.** A story's subtasks are one chain of `blocked_by` edges.
- **The depth rule.** Work sits exactly at milestone → story → subtask: no story without a subtask, no card below a
  subtask.

This is the roadmap's done-when for phase 05 ("a board with an unchained subtask or a wrong parent is refused before any
harness starts"). The rest of item 5.1 is section 9.

## 2. What planning does today

| Shape | Today | Where |
|---|---|---|
| Two subtasks of a story with no edge between them | **Accepted silently.** They are ordered by `created_at`, then id, and stacked in that order | `order_siblings` (the ready queue's sort); `stack_bases`. *Tried*: the recording `contract_run` previews four independent subtasks as one stack |
| A subtask blocked only by a card outside its story, or by a canceled sibling | **Accepted silently.** The edge is skipped; the card is ordered as if it had none. *Tried*: a subtask blocked by another story's subtask is previewed at level 0, beside that story | `order_siblings` (`if blocker_id not in by_id: continue`), `flatten_milestone` (out-of-play cards are dropped first) |
| A cycle among a story's subtasks, or among the stories | **Refused**: `CensusOrderError` | `order_siblings`, from `flatten_milestone` |
| A cycle among the stories' or the milestones' blockers | **Refused**: `DependencyCycleError` | `assert_no_blocker_cycles` (in `plan_levels`), `board_levels` |
| An open story with no subtask (a card of work parented to the milestone) | **Accepted silently, and reported as finished.** It is in no level and never runs. *Tried*: the dry run lists the `todo` story under `already_done` | `compute_levels` (no remaining subtask), `already_done_entries` |
| A card below a subtask | **Accepted silently.** The census reads two levels, so the card is in no plan; yet `milestone_is_open` counts it at any depth, so a board run calls its milestone open for ever. *Tried*: the dry run does not show the card | `flatten_milestone`, `milestone_is_open` |
| `run --story` given a milestone's or a subtask's id | **Refused**: `StoryNotFoundError` | `find_story` |
| `run --card` on a card with no parent | **Refused**: `ParentlessCardError` | `CardPreflightService` |
| `run --card` on a story, or on a card below a subtask | **Accepted silently**: any card with a parent is driven as a task | `CardPreflightService` reads the card and its parent only |
| A milestone with two or more open blockers to stack on (board run) | **Refused**: `MilestoneBlockersError` | `milestone_bases` |

## 3. The two rules

Words used below, as the code already uses them (`card_status`): a card is **out of play** when its status is
`canceled` or `archived`, **finished** when it is `done` or `merged`, **open** otherwise. A story's **live** subtasks are
its children that are not out of play. Each rule judges one **story** (a child of the milestone card) and is a pure
function of that story's node of the board's tree; an out-of-play story is never judged, and nothing under it is.

### 3.1 The chain rule

Judged for a story that is open and has at least one open live subtask (the stories `remaining_subtasks` gives work to).
Take its live subtasks in `order_siblings`' order. **Every subtask after the first must name the one before it in its
`blocked_by`**; each one that does not is a problem. That is the same as saying the edges among the live subtasks allow
exactly one order, so the creation-time tie-break is never used.

- A story with one live subtask passes. A story with none is the depth rule's.
- Finished live subtasks take part: the stack's bases are derived from the whole list, so a `done` first subtask must
  still be the blocker of the second.
- An extra edge is fine (the third blocked by the first and the second).
- **Only a live sibling is a link.** A blocker in another story, in another milestone, or out of play is not a link
  and is otherwise ignored, as today. So a subtask blocked only by another story's card is unchained unless it is the
  first, and canceling the middle card of a chain leaves the next one unchained until it is blocked by the card before
  the canceled one. Cross-story blockers are not refused for themselves in this cut (section 9).
- A story that is finished, or whose live subtasks are all finished, is not judged: nothing of it is dispatched. A board
  imported with old, finished, unchained milestones still previews as already done.
- A cycle among the subtasks stays `CensusOrderError`, raised as today.

Problem text, one per unchained subtask, in the order above:

```
subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id before>), the subtask before it
```

### 3.2 The depth rule

Two shapes, both a card of work with the wrong parent:

- **A story with no subtask**: the story is open and has no live subtask. Either a subtask was parented to the
  milestone, or the story was never cut. A finished story with no subtask is not judged.
- **A card below a subtask**: an open card whose parent is a live subtask of the story, or any card below one, with no
  out-of-play card in between. It is judged whatever the status of the story and the subtask above it: the card is open
  work no run would ever drive. A finished card down there is ignored; an out-of-play one hides what is under it.

Problem texts, the story's own first, then the deep cards in tree order:

```
story "<title>" (<id>) has no subtask
card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)
```

For a card deeper than one level below a subtask, `<parent ...>` is still its own parent card and the word stays
`subtask`.

Not judged by either rule: the milestone card's own status; a milestone with no story (it plans nothing, as today); a
root card with no children.

## 4. The refusal

One new error, `CardShapeError(ValueError)` in `runs/domain/errors.py`, raised by one pure function,
`assert_card_shape(milestone, only=None)`: it judges the milestone's stories in the tree's order (only the story whose
id is `only`, when given), each with the depth rule and then the chain rule, and raises when there is any problem:

```
card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again
```

Every problem of the milestone is in the one message. It is the only new name a caller sees.

Where it fires, and after what (an earlier refusal wins; each place is before any claim check, clock read, git call,
write or launch, so "before any harness starts" holds with room):

| Run | Place | Judges | After | Before |
|---|---|---|---|---|
| `--milestone`, fresh or resumed | `MilestonePreflightService` | every story | `CensusOrderError`, `DependencyCycleError` | `ClaimedError`, the git refresh |
| `--story`, fresh or resumed, and its dry run | `StoryCensusService.story_census` | the named story only | `StoryNotFoundError`, the two cycle refusals | `StoryBlockedError`, any branch lookup |
| `--board`, and its dry run | `BoardPreflightService.read` | every story of every open milestone, milestones in level order; the first misshapen milestone is the refusal | `MilestoneBlockersError` and all before it | `ClaimedError` |
| `--milestone --dry-run` | `DryRunService.milestone` | every story | the two cycle refusals | the preview is returned |

- A resume re-derives the stack from the board, so it is judged like a fresh run: a board reshaped while a run was
  stopped is refused until it is put right. `resume` reports it as it reports any refusal.
- A story run judges its own story, not its siblings: it dispatches nothing else, and a milestone still being cut can
  have one finished story run. (The cycle checks stay milestone-wide, as they are.)
- A board run is refused whole when one open milestone is misshapen: nothing has started, and a partial board run would
  hide the fault.
- `--card` is not judged: a card run derives no order and no stack (section 9).

## 5. Contracts that hold

- **The envelope and the exit codes.** The refusal prints `{"ok": false, "error": {"type": "CardShapeError", "message":
  ...}}` and exits 3, through the existing `RunRefused` and `ResumeRefused` results (a `ValueError` already becomes one,
  its class name the type). No new result variant, no new exit code, no change under `runs/contract/` or `unlit/cli/`.
- **Nothing is written.** No run row, no claim, no lease, no event, no comment, no branch, no worktree, no file under the
  data folder; the ten event kinds and the `gseq` order are untouched.
- **Every other refusal keeps its text and its place.** *Tried*: with the rules wired as in section 4, every test of
  the gate passes unchanged (12,868; the guard test aside, which the throwaway prototype file tripped). Had a story run
  judged its whole milestone, three tests of `test_dry_run_service.py` would have turned.
- **A well-shaped board plans exactly as before.** The rules only refuse; they order nothing.
- **The recordings stay as they are.** One recorded command changes its answer (section 6).

## 6. The deviation

`am` runs a milestone with unchained subtasks (in creation order), ignores a card below a subtask and plans nothing for
a story without one. `unlit` now refuses all three. One section in `docs/project/engine-deviations.md`, "A misshapen
milestone is refused before anything starts", in that file's style: what `am` does, what `unlit` does, what it differs
from, the commit, and what the replay expects.

**What it differs from.** *Tried*: with the rules wired, the scenario tier fails one test of 2,475, the replay of
`contract_run`; across the 71 recordings exactly one command is affected. `contract_run`'s board is a
story of four independent subtasks, and its row `dry-run-creates-nothing` (`run --milestone <M> --dry-run`, the only
successful dry run in any recording) is recorded with the plan and exit 0; `unlit` now answers the refusal and exit 3.
Every other use of that board is a `--card` run, a usage error or an earlier refusal, and no other scenario has an
unchained story, a story without a subtask or a card below a subtask.

**The replay.** The recording is not edited. The replay's support code under `tests/scenario/` gets the two things it
already has a form for:

- one `Expectation` in `replay_expected.py` (name `card-shape-refusal`, its deviation the new section's anchor) that, in
  a body whose `scenario` is `contract_run`, rewrites that one command's `envelope` and `exit_code` to the refusal's and
  changes nothing else, with its rows in `test_each_expectation_rewrites_only_its_form`;
- one `Seam` in `replay_seams.py` on `contract_run.RUN_EXPECTS["dry-run-creates-nothing"]`, so the scenario's own check
  expects that refusal (it still checks that the command creates nothing);
- the `contract_run` row of `docs/project/engine-test-map/replay.md` lists the new deviation.

What the rewritten row proved (a multi-subtask story previews as one stack) moves to an acceptance test on the same
board with its subtasks chained.

## 7. Tests by tier

| Tier | Where | What |
|---|---|---|
| unit | `tests/modules/runs/application/logic/test_unchained_subtasks.py` | the chain rule: every bullet of 3.1 a row, the text pinned |
| unit | `tests/modules/runs/application/logic/test_misplaced_cards.py` | the depth rule: every case of 3.2 a row, the texts pinned |
| unit | `tests/modules/runs/application/logic/test_assert_card_shape.py`, `tests/modules/runs/domain/test_errors.py` | the message; story order; `only`; nothing raised for a well-shaped tree |
| integration | `tests/modules/runs/application/services/test_{milestone_preflight,story_census,board_preflight,dry_run}_service.py` | the place of the refusal among the others, and that nothing is read or written after it |
| integration | `tests/modules/runs/application/test_run.py`, `test_resume.py` | one row per kind of run: `RunRefused` / `ResumeRefused` with kind `CardShapeError`, nothing recorded, no git, no launch |
| acceptance | `tests/acceptance/test_engine_commands.py` | through `bootstrap/` on a real board: an unchained milestone's dry run prints the envelope with exit 3 and creates nothing; the same board chained previews one stack of four |
| scenario | `tests/scenario/` (its own CI job) | the replay of `contract_run` with the expectation and the seam of section 6; nothing else changes |

No rendering test (no new result), no git or soak test. A story's own test of a rule is written before the rule.

## 8. The cut

Three stories, six cards. Stories 1 and 2 need nothing from each other and each adds two new files, so the two lanes
cannot conflict; story 3 needs both rules, so its base is the merge of their tips.

```
M05.1 card-shape rules
  S1 The chain rule                                   (no blocker)
    05.1.1.1 runs: the chain rule
  S2 The depth rule                                   (no blocker)
    05.1.2.1 runs: the depth rule
  S3 The refusal                                      (blocked by S1 and S2)
    05.1.3.1 runs: the card-shape check
    05.1.3.2 runs: the refusal in the preflights      (blocked by 05.1.3.1)
    05.1.3.3 runs: the refusal in the milestone dry run, and the replay   (blocked by 05.1.3.2)
    05.1.3.4 docs: the card-shape rules               (blocked by 05.1.3.3)
```

- `05.1.3.2` makes the deviation and writes its section; the story and the board dry run come with it, since they go
  through the same two services. No recording differs yet.
- `05.1.3.3` is the card that turns the recorded row, so the replay's expectation, its seam and the acceptance tests are
  its own; it also runs the replay of `contract_run`, which the three gates do not collect (66 tests, about a minute).
- `05.1.3.4` reads the code, not this spec: a `Runs` part in `README.md` saying what shape a run accepts, each refusal's
  text and how to put the board right.

The cards are made by `docs/superpowers/plans/m051-cards.sh` (`unlit add`, `unlit block`); it was tried in a temporary
data folder, and the dry run of the result is two stories at level 0, the third at level 1 on `m051/base-<id>`.

The milestone obeys the rules it builds. The tool that runs it is a fixed copy of `dev` without them, so nothing judges
the run; the dry run and `unlit tree` are the check.

## 9. Out of scope

Left for the rest of item 5.1, after the switch:

- `run --card` on a card at the wrong depth.
- A subtask's blocker outside its story, refused for itself (today and here: not a link, otherwise ignored).
- Rules that need judgement or other data: an empty `blocked_by` between stories that should depend, short ids unique
  within a milestone, a reorder after branches exist, a changed branch prefix, card size.
- A command that checks a board without planning a run (`unlit check`), and `setup-milestone` calling it (item 5.2).
- The check at `unlit add` or `unlit block` time: the board stays free; only a run is refused.
- Any change to the envelope, the events, the store, the role files, or `unlit.toml`.
