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

---

# 4.12 runs: checkpoints are continued once and the report lists every story planned — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Over the rounds of a milestone run that plans again, no recorded checkpoint is continued twice, and the `done` report's `levels` list every story any plan of the run held, carried by `carried_levels`.

**Architecture:** Everything lives in `MilestoneEngineService._supervised` and in `run`
(`unlit/modules/runs/application/services/milestone_engine_service.py`). `_supervised` keeps the recorded checkpoints
untouched and computes each round's checkpoints from them with one new module-level helper `_unspent` (less
`watch.taken`, less `resolver_card_id(o.story)` of every carried outcome with a base). It also keeps the levels in force,
folded with `carried_levels` at the point a new preflight becomes the one in force, and answers them as a fifth value;
`run` hands them to `done_payload` at its two `done` ends.

**Tech Stack:** Python 3.13, pytest (+ xdist), the real engine wired by `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/4-12-runs-checkpoints-4b185122.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` all green at the end of the card.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay).
- Docstrings state the contract only: no history, no milestone, no implementation, no comparison with `am`.
- No new helper in `tests/fakes/`; helpers come from `milestone_program.py`, `wired.py`, `tests/modules/runs/builders.py` or the test file itself.
- Existing tests and assertions are not changed (a new keyword parameter with a default on a test-file helper is allowed; its existing callers keep their behaviour).
- No change to `carried_levels`, `carried_outcomes`, `supervisor_plan`, `PlanWatchService`, `LaneService`, `ReplanService`, `domain/`.
- Nothing stored changes shape: no new field, notice, event kind, status or column.
- Size: about 120 lines; stop and report if `git diff -M --numstat` (plans and specs not counted) passes 400 changed lines.
- Temporary files only through `tempfile` / `tmp_path`; never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Hand commits on a card branch need the `Plan-Hash` trailer the run gives; copy it from the card's earlier commit (`git log -1 --format=%B`) if the workflow asks you to commit by hand.

## Review Focus

1. A run with one round (no replan, a story run, no `replans`): the report's `levels` must be exactly today's — covered by every existing `done` test (`a_clean_report`, `test_a_clean_run_leaves_...`); `carried` is `pre.levels` itself when no replan happens. No new test.
2. A fresh run with two replans: no round's plan may become `resuming` — Task 1 adds `test_a_fresh_run_is_resuming_in_no_round` (two replans via `joining_a2_then_a3`, a supervisor recording `plan.resuming`).
3. A resumed run: every round's plan is `resuming`, also round 2 where the filter may leave the dict empty — Task 1 adds `test_a_resumed_run_is_resuming_in_every_round` (records `plan.resuming` and the checkpoint keys per round).
4. A recorded checkpoint of a card no round has taken yet keeps its checkpoint in the next round — pinned by `_unspent`'s rule (filter by `watch.taken` only); Task 1's test 3 asserts round 2's keys are the recorded ones less exactly the taken cards.
5. A replan answering `None`, `PlanRefused` or the preflight in force does not change the carried levels — structurally the loop returns before the fold; `test_a_round_that_changes_nothing_or_escalates_is_the_last_round` and the existing `done` report tests keep it. No new test (the size budget). The `base-<story>` resolver checkpoint case has no named test either: the file has no resumed merged-base helper, and building one would pass the budget.

---

## File Structure

- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` — `_supervised` (checkpoints per round, carried levels, 5-tuple), `run` (unpack, two `done_payload` calls), new private `_unspent`, `run` docstring.
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` — `killed_at_the_review` gains a keyword `a_cards`, a `PlansSeen` supervisor, four new tests.

Two tasks, each green on its own: Task 1 the checkpoints (B1, T1 and the review-focus tests), Task 2 the levels (B2, T2) and the docstring (B3).

---

### Task 1: Each round's checkpoints are the recorded ones less the spent ones

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (imports at top; `_supervised` at about lines 336-386; new helper after `_rows_over`, about line 405)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (`killed_at_the_review` at line 995; new tests appended at the end of the file, after `test_a_cancel_after_a_replan_reports_the_replans_warnings`)

**Interfaces:**
- Consumes: `PlanWatchService.taken -> frozenset[str]` (a property); `resolver_card_id(story_id: str) -> str` from `unlit.modules.runs.application.logic.merged_base`; `LaneOutcome.story: str | None`, `LaneOutcome.base: RootPlan | None`; `supervisor_plan(..., checkpoints: Mapping[str, Any] | None)`.
- Produces: `_unspent(recorded: Mapping[str, RunCheckpoint] | None, watch: PlanWatchService | None, outcomes: Sequence[LaneOutcome]) -> dict[str, RunCheckpoint] | None` (private to the module). `_supervised` still answers a 4-tuple in this task.

- [ ] **Step 1: Give `killed_at_the_review` the story's cards as a keyword**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, replace the head of `killed_at_the_review` (lines 995-1000):

```python
def killed_at_the_review() -> Wired:
    """A board of `A` (`a1`, then `a2`) and of `B` (`b1`), blocked by `A`, whose run of `M` died while the review of `a1`
    ran: the attempt and the checkpoint of that review are open, and the rows of the run and of `a1` are then recorded
    `escalated`. The agents pass from now on."""
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
```

with:

```python
def killed_at_the_review(a_cards: Sequence[str] = ("a1", "a2")) -> Wired:
    """A board of `A` (the subtasks `a_cards` in order, `a1` first) and of `B` (`b1`), blocked by `A`, whose run of `M`
    died while the review of `a1` ran: the attempt and the checkpoint of that review are open, and the rows of the run
    and of `a1` are then recorded `escalated`. The agents pass from now on."""
    w = a_board(a_story("A", *a_cards), a_story("B", "b1", blocked_by=["A"]))
```

The rest of the function body stays as it is. Every existing caller calls it with no argument and keeps `("a1", "a2")`.

- [ ] **Step 2: Add the plan-recording supervisor and the four tests**

Append at the end of the test file:

```python
@dataclass(frozen=True)
class PlanSeen:
    resuming: bool
    checkpoints: frozenset[str]


class PlansSeen(SuperviseService):
    """A supervisor that adds, for the plan of each `supervise` call, whether it is `resuming` and the card ids of its
    checkpoints to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[PlanSeen]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(PlanSeen(plan.resuming, frozenset(plan.checkpoints)))
        return await super().supervise(plan, **given)


def plans_seen(w: Wired, seen: list[PlanSeen]) -> SuperviseFactory:
    """The supervisors of `w`, each adding what the plan of its calls resumes to `seen`."""
    return lambda run, poster: PlansSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def reset_a1_and_add_b2(w: Wired) -> None:
    """While `b1` is implemented, `a1` is set back to `todo` and `b2` joins `B`, blocked by `b1`: the run plans again."""

    def reset_and_add() -> None:
        marked(w, "a1", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("b1", "implement"): reset_and_add})


def test_a_resumed_runs_checkpoint_is_continued_once_and_not_after_a_replan():
    w = killed_at_the_review(a_cards=("a1",))
    reset_a1_and_add_b2(w)

    drive(w, resumed(w), replans=w.replans())

    assert [step for step in phases(w) if step[0] == "a1"] == [
        ("a1", "review"), *(("a1", phase) for phase in TASK_PHASES),
    ]
    assert ("b2" in launched(w), stored(w).status) == (True, "done")


def test_a_resumed_run_is_resuming_in_every_round_with_the_recorded_checkpoints_less_the_taken_cards():
    w = killed_at_the_review(a_cards=("a1",))
    recorded = checkpoints_read(w)
    assert recorded is not None
    reset_a1_and_add_b2(w)
    seen: list[PlanSeen] = []

    drive(w, resumed(w), plans_seen(w, seen), replans=w.replans())

    assert seen == [
        PlanSeen(True, frozenset(recorded)),
        PlanSeen(True, frozenset(recorded) - {w.ids["a1"], w.ids["b1"]}),
    ]


def test_a_fresh_run_is_resuming_in_no_round():
    w = a_board(a_story("A", "a1"))
    joining_a2_then_a3(w)
    seen: list[PlanSeen] = []

    drive(w, of_m(w), plans_seen(w, seen), replans=w.replans())

    assert seen == [PlanSeen(False, frozenset())] * 3
```

Notes for the engineer:
- `dataclass` is already imported at the top of the file (`from dataclasses import dataclass, field, replace`); `Sequence`, `GraphRunner`, `LaneService`, `SuperviseService`, `SupervisorPlan`, `LaneOutcome`, `CardSeed`, `marked`, `TASK_PHASES` are imported too. Add no import unless ruff says one is missing.
- `checkpoints_read(w)` enters and leaves the recorded stage once (it holds and releases the lease, refreshes git, re-records the run `started` and re-opens rows). If that makes the following `drive(w, resumed(w), ...)` behave differently (for example it refuses), drop the `checkpoints_read` call and instead assert `seen[0] == PlanSeen(True, seen[0].checkpoints)`, `w.ids["a1"] in seen[0].checkpoints`, and `seen[1] == PlanSeen(True, seen[0].checkpoints - {w.ids["a1"], w.ids["b1"]})`. Say in the report which you used.
- In `test_a_fresh_run_is_resuming_in_no_round` two replans happen (`a2` joins, then `a3` joins), so three rounds. If the real run shows another number of rounds, the assertion is `seen == [PlanSeen(False, frozenset())] * len(seen)` together with `len(seen) >= 3`; do not weaken it further.

- [ ] **Step 3: Run the new tests to see them before the change**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "continued_once or resuming_in" -p no:randomly`

Expected:
- `test_a_resumed_run_is_resuming_in_every_round_...` FAILS: round 2's plan is `PlanSeen(False, frozenset())` (today the checkpoints become `None` after a replan).
- `test_a_fresh_run_is_resuming_in_no_round` PASSES (today's behaviour, pinned).
- `test_a_resumed_runs_checkpoint_is_continued_once_and_not_after_a_replan` may PASS before the change (today round 2 is not `resuming` and reads the store's open checkpoint). Write down which.
- If the T1 test fails because `a1` is not driven again in round 2 (for example it is marked `done` again instead), stop and report: that is a board/replan behaviour outside this card, and the test must not be loosened.

- [ ] **Step 4: Implement `_unspent` and use it every round**

In `unlit/modules/runs/application/services/milestone_engine_service.py`:

Add the import, in alphabetical place after the `integrated_payload` import:

```python
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
```

Add the import of the watch type next to the other services (after `plan_record_service`):

```python
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
```

In `_supervised`, rename the parameter `checkpoints` to `recorded_checkpoints` (keep its type `dict[str, RunCheckpoint] | None`), and replace the plan construction:

```python
            plan = supervisor_plan(
                pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
                base_branch=pre.base_branch, checkpoints=checkpoints,
            )
```

with:

```python
            plan = supervisor_plan(
                pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
                base_branch=pre.base_branch, checkpoints=_unspent(recorded_checkpoints, watch, outcomes),
            )
```

and replace the last line of the loop:

```python
            pre, checkpoints = new, None
```

with:

```python
            pre = new
```

In `run`, the call passes the recorded checkpoints positionally (`self._supervised(pre, recorded.rows, recorded.checkpoints, ...)`); it stays as it is.

After `_rows_over`, add:

```python
def _unspent(
    recorded: Mapping[str, RunCheckpoint] | None, watch: PlanWatchService | None, outcomes: Sequence[LaneOutcome],
) -> dict[str, RunCheckpoint] | None:
    if recorded is None:
        return None
    spent = set() if watch is None else set(watch.taken)
    spent.update(
        resolver_card_id(outcome.story) for outcome in outcomes if outcome.base is not None and outcome.story is not None
    )
    return {card: checkpoint for card, checkpoint in recorded.items() if card not in spent}
```

(No docstring is required on a private module function; if `xarch check --strict` asks for one, add: `"""The checkpoints of `recorded` whose card no pick of `watch` took and that resolve no base an outcome of `outcomes` carries; `None` for `None`. A new dict; `recorded` is not changed."""`.) If the line with `resolver_card_id(...)` passes the line-length limit ruff enforces, break it as:

```python
    spent.update(
        resolver_card_id(outcome.story)
        for outcome in outcomes
        if outcome.base is not None and outcome.story is not None
    )
```

`watch.taken` is read when the round's plan is made, which is what `_unspent` does since it is called in the `supervisor_plan(...)` argument at the top of each round. Round 1: nothing taken, no outcome, so the plan has all of `recorded`, as today.

- [ ] **Step 5: Run the new tests and the module's replan and resume tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "continued_once or resuming_in or resume or replan or resumed" -p no:randomly`
Expected: PASS, all of them.

Then: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: PASS.

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py && uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): every round of a resumed run resumes from the recorded checkpoints less the cards taken and the bases built"
```

(Add the `Plan-Hash` trailer of the card if the workflow asks for hand commits.)

---

### Task 2: The `done` report's levels are the carried levels; the docstring

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (imports; `run` at about lines 220-334 incl. its docstring; `_supervised`)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (append at the end)

**Interfaces:**
- Consumes: `carried_levels(earlier: Sequence[Sequence[PlannedStory]], latest: Sequence[Sequence[PlannedStory]]) -> list[list[PlannedStory]]` from `unlit.modules.runs.application.logic.carried_levels`; `done_payload(run_id, levels, completed, tips, warnings)`; `_unspent` from Task 1.
- Produces: `_supervised(...) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str], Sequence[Sequence[PlannedStory]]]` — the fifth value is the levels carried over every round.

- [ ] **Step 1: Write the failing test**

Append at the end of the test file:

```python
def test_the_reports_levels_hold_a_story_finished_before_the_replan():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = drive(w, of_m(w), replans=w.replans())

    assert report["levels"] == [{"level": 0, "stories": [w.ids["B"], w.ids["A"]]}]
    assert phases(w).count(("a1", "implement")) == 1
    assert report["completed"] == [w.ids["a1"], w.ids["b1"], w.ids["b2"]]
```

Why this shape: round 1's plan is `[[A (level 0)], [B (level 1)]]`; round 2's plan holds only `B`, pending, at level 0 (its blocker `A` is finished). `carried_levels(earlier=[[A0], [B1]], latest=[[B0]])` takes `B` from `latest` (level 0) and `A` from `earlier` (level 0): one level, `latest`'s story first, so `[[B, A]]`, which `done_payload` writes as `[{"level": 0, "stories": [B, A]}]`. If the real `completed` order differs (it follows the order the lanes finished), keep the three ids and assert `sorted(report["completed"]) == sorted(w.ids[t] for t in ("a1", "b1", "b2"))` with `len(report["completed"]) == 3`.

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py::test_the_reports_levels_hold_a_story_finished_before_the_replan`
Expected: FAIL on the first assertion: `report["levels"] == [{"level": 0, "stories": [<B id>]}]`.

- [ ] **Step 3: Keep and answer the carried levels**

In `milestone_engine_service.py`, add the imports in alphabetical place:

```python
from unlit.modules.runs.application.logic.carried_levels import carried_levels
```

(after the `bases_payload` import, before `carried_outcomes`), and

```python
from unlit.modules.runs.domain.supervisor_plan import PlannedStory
```

(after the `unlit.modules.runs.domain.resume` import).

Change the return annotation of `_supervised` to:

```python
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str], Sequence[Sequence[PlannedStory]]]:
```

Before `while True:` in `_supervised`, after `known: set[str] = set()`, add:

```python
        carried: Sequence[Sequence[PlannedStory]] = pre.levels
```

Change the three `return` statements inside the loop:

```python
                return outcomes, pre, rows, warnings
```

each to:

```python
                return outcomes, pre, rows, warnings, carried
```

and the last line of the loop (Task 1 left it as `pre = new`) to:

```python
            carried = carried_levels(carried, new.levels)
            pre = new
```

`supervisor_plan(...)` keeps `pre.levels`: each round is supervised over the preflight in force's own levels, never over `carried`.

In `run`, change the unpacking:

```python
        outcomes, pre, rows, rounds = await self._records.controlled_async(
```

to:

```python
        outcomes, pre, rows, rounds, levels = await self._records.controlled_async(
```

and both `done_payload(pre.run_id, pre.levels, completed, pre.tips, warnings)` calls (the story-run `done` end and the milestone `done` end after Integrate) to:

```python
done_payload(pre.run_id, levels, completed, pre.tips, warnings)
```

No other end changes.

With no replan, `carried` is `pre.levels` itself, so every existing `done` report is byte-for-byte today's.

- [ ] **Step 4: Run the test to see it pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py::test_the_reports_levels_hold_a_story_finished_before_the_replan`
Expected: PASS.

- [ ] **Step 5: Update the `run` docstring (B3)**

In the `run` docstring, replace the sentence:

```
Each round supervises the plan in force with its rows (the recorded checkpoints in the first round
        only) and carries the outcomes of the rounds before it (`carried_outcomes`).
```

with:

```
Each round supervises the levels of the preflight in force with its rows and carries the outcomes of
        the rounds before it (`carried_outcomes`). On a resume every round's plan is `resuming`, with the recorded
        checkpoints less every card any pick of the watch took and less the resolver card `base-<story>` of every merged
        base an outcome carries, so a checkpoint is continued at most once; on a fresh run no round's plan is
        `resuming`.
```

(Keep the line breaks at the docstring's existing width of 120 columns; reflow the lines around the change so none is ragged.)

And replace:

```
else `done_payload`'s, with `integrated` as its
        last key on a milestone run;
```

with:

```
else `done_payload`'s over the levels carried over every round
        (`carried_levels`), so a story finished in a round before a replan is still listed, with `integrated` as its last
        key on a milestone run;
```

Read the docstring afterwards in full: it must still say nothing about history, milestones or implementation, and no `#` comment is added.

- [ ] **Step 6: Run the file, lint and architecture check**

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: PASS.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no findings.

Run: `git diff -M --numstat dev...HEAD -- unlit tests` (or against the card's base) and confirm the code and tests total stays under 400 changed lines.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): the done report lists every story any plan of the run held, at the level its newest plan gave it"
```

(Add the `Plan-Hash` trailer of the card if the workflow asks for hand commits.)

---

## Self-review (done by the planner)

- Spec coverage: B1 → Task 1 (`_unspent`, each round, `None` stays `None`, `recorded` never changed, round 1 = all). B2 → Task 2 (`carried`, fold only after a new preflight, plan from `pre.levels`, both `done` ends). B3 → Task 2 Step 5. T1 → Task 1 test 1. T2 → Task 2 Step 1. Review focus: fresh run with two replans → Task 1 test 3; resumed run's round 2 `resuming` with only taken cards removed → Task 1 test 2; one round byte-for-byte → existing tests; `None`/`PlanRefused`/same preflight → early `return` before the fold; `base-<story>` → no test (budget), covered by `_unspent`'s rule.
- Placeholders: none.
- Types: `_unspent(recorded, watch, outcomes)` is defined in Task 1 and used unchanged in Task 2; `_supervised` returns a 4-tuple after Task 1 and a 5-tuple after Task 2, and `run` is updated in the same task as the return.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text eebf3414 -->
