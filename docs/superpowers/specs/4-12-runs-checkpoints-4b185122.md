# 4.12 runs: checkpoints are continued once and the report lists every story planned

Card `4b185122`, milestone live-board-3, plan key `live-board-3/engine-carried`. Second half of plan card 4.11
(the first half, card 4.11 `a548b34e`, is merged at `2f0d63b3`/`e4dd6059`: the steps, the known faults, the rows in
force).

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

Over the rounds of a milestone run that plans again, no checkpoint is continued twice, and the report's `levels`
still name a story that finished in a round before the last replan.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-ORDER`: cards and stories that have not started run in the order and on the stack the board gives at the replan. | design l.211 |
| `R-ONCE`: a card this run built is not built again because the board missed its `done` mark. | design l.215 |
| `R-REPORT`: a run that planned again reports every completed card once; a refused end reports them. | design l.226 |
| `carried_levels(earlier, latest)`: every story any plan of the run held as pending, once, at the level its newest plan gave it; within a level the newest plan's stories first. | design §6.1 l.498-501 |
| Each round's supervisor plan: `checkpoints` are the recorded stage's less the taken cards and `base-<story>` of every base an outcome carries; `None` stays `None`; so a checkpoint is continued at most once. | design §6.2 l.596-597 |
| The levels in force are `carried_levels`. | design §6.2 l.604-605 |
| After the loop every end reads the last preflight and rows; the report's `levels` are the carried ones, so a story finished in an earlier round is still listed. | design §6.2 l.607-609 |
| Checkpoints are read once, at the recorded stage. A card added later has none and starts afresh. A card taken, and a base built, are filtered out. | design §6.3 l.634 |
| A built card set back to `todo` and planned a second time is taken but not settled; when its lane picks it, it is in hand again. | design §6.3 l.650-653 |

Where the design or the plan differs from the card, the card is right.

## Behavior

All of it is in `MilestoneEngineService._supervised` and in what `run` does with its answer
(`unlit/modules/runs/application/services/milestone_engine_service.py`). A story run, and a run without `replans`,
behave exactly as today: one round, `pre.levels` in the report, the recorded checkpoints in the one supervisor plan.

### B1. The checkpoints of each round

Let `recorded` be the checkpoints the recorded stage handed the engine (`recorded.checkpoints`, a mapping by card id,
or `None` for a fresh run).

- `recorded is None` (a fresh run): every round's supervisor plan is made with `checkpoints=None`, so no round's plan
  is `resuming` (`supervisor_plan`, `logic/supervisor_plan.py:35`). This is today's behavior for round 1 and stays so
  for every later round.
- `recorded` is a mapping (a resumed run): every round's supervisor plan is made with a new dict holding each entry of
  `recorded` whose card id is
  - not in `watch.taken` (every subtask id any pick of the run's one watch ever took, read when the round's plan is
    made; it never shrinks), and
  - not `resolver_card_id(o.story)` (`base-<story id>`, `logic/merged_base.py`) for any outcome `o` the run carries
    so far whose `o.base` is not `None`.

  The plan is `resuming` in every round, also when the filter leaves the dict empty.
- Round 1: nothing is taken and no outcome exists yet, so round 1 sees all of `recorded`, as today.
- Consequence a caller can rely on: a card whose checkpoint was continued in one round, and that is driven again in a
  later round (a built card a person set back to `todo`), is driven from its start in that later round, not from the
  checkpoint. A card of the recorded stage that no round has taken yet keeps its checkpoint: no card this process did
  not take loses one.
- The filter is computed from `recorded` each round, never from a mapping the lanes changed. `recorded` itself is not
  changed.

Today's code sets the checkpoints to `None` after the first replan: a resumed run's later rounds are not `resuming`,
and a lane there falls back to the card's newest open `task` checkpoint (`lane_service.py:274`). After this card a
resumed run's later rounds are `resuming` with the filtered recorded checkpoints, and a lane continues only from
those.

### B2. The levels in force and the report's `levels`

- The run keeps the levels in force: `pre.levels` before round 1; after each replan that answers a new preflight
  `new`, `carried_levels(<levels in force>, new.levels)` (`logic/carried_levels.py`). It is updated at the same point
  where `new` becomes the preflight in force (after the steps of 4.11), and only then: a replan that answers the
  preflight in force, `None` or `PlanRefused` leaves it as it was.
- The supervisor plan of every round is made from the preflight in force's own `levels` (`pre.levels`), never from the
  carried levels: a story that finished in an earlier round is not driven again because it is carried.
- `_supervised` answers the carried levels beside what it answers today; `run` hands them to `done_payload` at both
  ends that call it (the story-run `done` end and the milestone `done` end after Integrate). No other end changes: the
  `canceled`, `stopped`, lane-`escalated` and Integrate-`escalated` payloads carry no `levels` today and carry none
  after this card.
- So the `done` report's `levels` hold every story any plan of the run held as pending, once, in rising level order,
  each at the level its newest plan gave it, the newest plan's stories first within a level, then the others in their
  earlier order. With one round (no replan, a story run, no `replans`) the carried levels equal `pre.levels`, and the
  report is byte-for-byte today's.
- Level indices in the report are `done_payload`'s: counted from 0 over the levels given.

### B3. Docstrings

The docstring of `MilestoneEngineService.run` is updated to the contract above: it says today "the recorded
checkpoints in the first round only" and is silent on the report's levels after a replan. It must state: on a resumed
run every round's supervisor plan is `resuming`, with the recorded checkpoints less the cards ever taken and less the
resolver card of every merged base an outcome carries; on a fresh run no round's plan is `resuming`; every round is
supervised over the levels of the preflight in force; the `done` report's `levels` are the levels carried over every
round (`carried_levels`), so a story finished in an earlier round is listed. Contract only: no history, no milestone,
no implementation. No `#` comments.

### Error paths

Nothing new can raise. `carried_levels` raises nothing; `watch.taken` takes the watch's lock and raises nothing. An
exception of a round, a replan or a step propagates exactly as it does today. Nothing stored changes shape: no new
field, notice, event kind, status or column; the only stored effect is that a later round's lanes read their
checkpoint from the filtered recorded mapping instead of the store's open checkpoint.

## Tests

Both in `tests/modules/runs/application/services/test_milestone_engine_service.py`, the engine's service tier: they
drive the real engine wired as `bootstrap/` wires it (`wired`, real `git` in the sandbox, the scripted agent and
fake clock as the only edges), because the behavior is the engine's loop over real lanes, a real watch and a real
replan, which no unit of `logic/` holds. No new helper goes into `tests/fakes/`; helpers come from
`milestone_program.py`, `wired.py` and `tests/modules/runs/builders.py`.

### T1. `test_a_resumed_runs_checkpoint_is_continued_once_and_not_after_a_replan`

Setup:
- A board of story `A` with one subtask `a1`, and story `B` with `b1`, blocked by `A`. The run of `M` is killed while
  `a1`'s review runs, and the run row and `a1`'s row are then recorded `escalated`, exactly as `killed_at_the_review`
  (line ~995) does for its two-card `A`; then `playing(w)` again. The open review checkpoint of `a1` is what the
  recorded stage reads. (`killed_at_the_review` itself has `a2` after `a1`, so `a1` there always has a built card after
  it; the test needs a story whose only card is the resumed one. A helper taking the story's cards, or a sibling
  helper in the test file, is the planner's choice; existing tests and assertions are not changed.)
- During `("b1", "implement")`, one effect: `marked(w, "a1", "todo")` (the resumed card set back with no built card
  after it), and `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))` (a new card: drift, so the run plans
  again; the reset of a taken card alone is not drift).
- `drive(w, resumed(w), replans=w.replans())`.

Assertions:
- The launches of `a1`, from `phases(w)`, are first `("a1", "review")` (round 1 continues the checkpoint at the
  review) and then every phase of `TASK_PHASES` in order (round 2 drives it again from its start): exactly
  `[("a1", "review"), *(("a1", phase) for phase in TASK_PHASES)]`. A round 2 that continued the checkpoint again would
  show a second `("a1", "review")` with no `explore` before it.
- `b2` is driven (`"b2" in launched(w)`) and the run ends `done` (`stored(w).status == "done"`).

Today's code also starts `a1` afresh in round 2, but for another reason (the plan is not `resuming` and the lane
reads the store's open checkpoint), so this test may pass before the change; it pins the contract against an
implementation that hands the recorded checkpoints to every round unfiltered. The implementer runs it before and
after and says which it was.

### T2. `test_the_reports_levels_hold_a_story_finished_before_the_replan`

Setup, the board and steering of `test_the_rows_of_a_story_the_new_plan_does_not_plan_are_still_there` (line ~1808):
- `a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))`.
- `playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})`.
- `report = drive(w, of_m(w), replans=w.replans())`.

Assertions:
- `report["levels"] == [{"level": 0, "stories": [w.ids["B"], w.ids["A"]]}]`: round 2's plan holds only `B`, pending,
  at level 0 (a finished blocker holds nothing back, `compute_levels`); `A`, finished in round 1, is carried at the
  level its last plan gave it, 0, after the newest plan's story. The planner confirms the exact shape by reading
  `done_payload` and `carried_levels`; if the run's real report shows another order, the assertion follows
  `carried_levels`' contract, not this text.
- `A` is not driven again: `phases(w).count(("a1", "implement")) == 1`.
- `report["completed"]` holds `a1`, `b1` and `b2`.

This test fails before the change: the report's `levels` are those of the last preflight, `[{"level": 0, "stories":
[B]}]`.

## Review focus (for the planner)

- A resumed run whose recorded checkpoints include `base-<story>` of a story whose merged base a lane built in round 1:
  round 2 must not continue the resolver from that checkpoint. No named test; the planner adds one only if it fits in
  the size budget with the `merged base` helpers the file already has.
- A resumed run where a card of the recorded checkpoints was never taken in round 1 (its story's lane did not reach
  it before the replan): it must keep its checkpoint in round 2.
- A fresh run with two replans: no round's plan may become `resuming` (`None` stays `None`).
- A run with one round: the report's `levels` are exactly today's.
- A replan answering `None`, `PlanRefused` or the preflight in force must not change the carried levels.

## Out of scope

- The ends of a run after replans: the `PlanRefused` end, D13's rows left `started`, `run_total` (cards 4.14 to 4.16).
- A store or a board that refuses while a round is prepared (card 4.13).
- The steps, known faults and rows in force of a replan (card 4.11, done).
- Any change to `carried_levels`, `carried_outcomes`, `supervisor_plan`, `PlanWatchService`, `LaneService`,
  `ReplanService`, `domain/`, or the frozen files the card lists.

## Size

About 120 lines, code and tests: two files, `milestone_engine_service.py` and its test file. Stop and report where
it would split above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
