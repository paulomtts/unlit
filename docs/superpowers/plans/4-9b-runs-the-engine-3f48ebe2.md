# 4.9b runs: the engine plans again between cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A card added to a running milestone is built by the same run, before Integrate.

**Architecture:** `MilestoneEngineService` takes an optional `ReplanService`. Its private coroutine `_supervised`
(run inside the one `controlled_async` window) becomes a loop of rounds: supervise the plan in force with one watch,
carry the outcomes, and, unless a stop, an escalation or an unchanged board ends it, ask `replan` and record the new
plan's rows before the next round. Everything after the loop already reads the coroutine's last `pre` and `rows`.

**Tech Stack:** Python 3.13, asyncio, pytest (application-service tier over the wired program), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-9b-runs-the-engine-3f48ebe2.md` (copied in full below; it wins over this plan
wherever they differ).

---

## The spec

### 4.9b runs: the engine plans again between cards

Card `3f48ebe2`, the second part of plan card 4.9 (the first part, `01122cf1`, moved the lanes into the private
coroutine `MilestoneEngineService._supervised`). Goal: **a card added to a running milestone is built by the same
run, before Integrate.**

Sources, and which one wins:

- the card text (wins wherever it differs from the documents below);
- plan card 4.9: `git show docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md`, lines 656-683;
- the plan's rules for every card, same file, from line 45 (`## Rules for every card`);
- design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`:
  D1 (lines 331-340), D6 (lines 384-388), section 6.2, the engine paragraph (lines 594-612) and the `replan`
  contract (lines 566-592), section 6.3 (lines 623-733);
- `CLAUDE.md` and `AGENTS.md` of this repository.

Where the design and the card differ, this spec follows the card. The differences that matter here: the design's
`replan(..., prepare=...)` argument and the engine's `prepare` (board catch-up, re-roll, `board_fault_known`
notices) do not exist yet and are not built here; `replan` as built today takes no `prepare`
(`unlit/modules/runs/application/services/replan_service.py:86-97`). The design's carried rows, carried levels and
trimmed checkpoints (design lines 596-606) belong to cards 4.11 and 4.12.

### 1. Observable behaviour

#### 1.1 Construction

`MilestoneEngineService.__init__` takes one more argument, last, keyword or positional:
`replans: ReplanService | None = None` (card; plan line 660; design D6 line 386). Construction still reads and
writes nothing beyond the one `workflow_digests(None, None)` call it makes today. Every existing caller, which passes
eleven arguments, builds an engine with `replans=None`.

#### 1.2 The run without the loop

`run` behaves exactly as today, call for call and write for write, when either holds:

- the engine was built with `replans=None`; or
- `pre.run_record.config.story_id` is not `None` (a story run), whatever `replans` is.

In both cases the lanes are supervised exactly once, and `SuperviseService.supervise` is called with the same
arguments as today: **no `watch` keyword is passed** (some test supervisors take fixed keywords), `replans.watch` is
never called and `replans.replan` is never called (card: "Without `replans`, or for a story run, `run` does exactly
what it does today"; design D6).

#### 1.3 The run with the loop

With `replans` given and a run whose `config.story_id` is `None`, the work handed to
`RunRecords.controlled_async(work, token=recorded.token, stop=stop)` is still the one private coroutine, now a loop.
Before it, as today and only once: the start flush, the re-roll, the poster bound to `(pre.run_id, recorded.token)`,
the one `StopSignal`, the one supervisor `self._supervisors(pre.run_record, poster)` and the `task` digest.

Made once, before the first round (and so after the start flush and the re-roll):

- `watch = replans.watch(pre)` with the first `pre`;
- `accepted = pre.milestone_card` when the first `pre.resumed is None` (a fresh run), else `None`. The same
  `accepted` is passed to every replan of the run, also after a new preflight replaced `pre`.

Each round, with the preflight in force `pre` and the rows in force `rows` (the recorded stage's in the first round):

1. `plan = supervisor_plan(pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
   base_branch=pre.base_branch, checkpoints=...)`. `checkpoints` is `recorded.checkpoints` in the first round and
   `None` in every later round, so a checkpoint is continued at most once (the design's finer rule, design line 596,
   is card 4.11/4.12's).
2. `latest = await supervise.supervise(plan, repo_dir=pre.root, commands=..., allow_no_verification=...,
   task_digest=..., max_concurrent=pre.max_concurrent, stop=stop, slots=slots, watch=watch)`.
3. `outcomes = carried_outcomes(outcomes, latest, pre.plan.stories)`, with `outcomes = []` before the first round
   (`unlit/modules/runs/application/logic/carried_outcomes.py:9`).
4. The loop ends when `stop.requested` is not `None` (a pause or a cancel) or any outcome of `outcomes` has `kind`
   `"escalated"`.
5. `new = await replans.replan(pre, watch, stop, poster, accepted=accepted, waited=_to_completion,
   commands=commands, allow_no_verification=allow_no_verification)`, with `commands` the tuple the lanes get.
   - `new is pre` (the very object): nothing to plan, the loop ends.
   - `new` is `None` (a stop was requested) or a `PlanRefused`: the loop ends. Card 4.14 and 4.15 give these two
     their own ends; until then the run goes on to the ends as they are written today (section 1.4). Nothing wires
     `replans` before card 4.17.
   - `new` is another `MilestonePreflight`: `rows = await _to_completion(partial(self._plans.record_plan,
     new.levels, root=new.root, branch_prefix=new.branch_prefix))`, then `pre = new`, and the next round starts at
     step 1 with them.

The coroutine answers `(outcomes, pre, rows)`: the carried outcomes and the last preflight and rows.

Invariants across rounds (card; plan lines 668-671; design line 607):

- one supervisor, one poster, one `StopSignal` and one control window (one `controlled_async` call) serve every
  round;
- the lease is held once, by `recorded`; its token never changes and no lease is released or taken between rounds;
  the only claim change is `replan`'s own `reclaim` under that token;
- the run row is written `started` once, by `recorded`, and its end once, after the loop; nothing in the loop writes
  the run row. `record_plan` writes story and subtask rows only.

**Stop condition of the card.** If the loop turns out to need the lease released, or the run row written, between
two rounds, the implementer stops and reports it. The exploration found neither is needed (`record_plan` writes only
story and subtask rows; `replan` swaps claims under the held token).

#### 1.4 The ends, after the loop

Everything after `controlled_async` returns reads the last preflight and the last rows, unchanged in order and in
form from today: the completed list and warnings from the carried outcomes, `bases_payload(outcomes)`, the total
`sum(len(story.subtasks) for story in pre.plan.stories)` of the last plan, the cancel comments (`_comment_cancels`
reads the last rows), the escalated and paused ends, and Integrate. Integrate runs once, over the last plan's
stories, at the end, never between rounds.

The report of a fresh run has no `resumed` key, also when it planned again: `replan` answers `pre` with every field
but `milestone_card`, `plan`, `levels`, `tips`, `warnings` and `keys` kept, so `resumed` stays `None`
(`replan_service.py:124-126`).

#### 1.5 Error paths

- An exception of `replan` (for example `LeaseLostError` from `reclaim` or `record_notice`), of `record_plan`, of
  `replans.watch` or of a later round's supervisor or lanes propagates out of `run` unchanged, as an exception of the
  lanes does today: no final run row, no run-end comment.
- A cancellation of the awaiting task while `record_plan` runs on its worker thread waits for that thread to end
  (`_to_completion`), then propagates; the lease is not released under a write.
- A pause or a cancel requested while the lanes of a round run ends that round's lanes as today, then ends the loop
  at step 4. One requested while `replan` reads or waits makes `replan` answer `None`, which ends the loop; the end
  then reads `stop.requested` as today.
- An escalated lane in any round: `supervise` settles the watch (`watch.settle()`), the round answers, the loop ends
  at step 4, and the run ends `escalated` as today.

#### 1.6 Docstrings

- `run`'s docstring states the loop of 1.3 (the rounds, what ends the loop, `accepted`, the checkpoints of the first
  round only, the one supervisor, poster, stop, control window and lease, the run row written once before and once
  after, the ends reading the last preflight and rows, Integrate once) and that without `replans`, or for a story
  run, the lanes are supervised once with no watch. Contract only: no history, no card numbers, no implementation.
- The class docstring names the optional `replans`.

### 2. Test support

#### 2.1 `tests/modules/runs/application/wired.py`

`Wired.engine(self, supervisors=None, workflow_digests=None, integrations=None, replans: ReplanService | None =
None)`: the new argument last, handed to `MilestoneEngineService` as its last argument. Its docstring names it.
`ReplanService` is already imported there (`Wired.replans`, line 272).

#### 2.2 `tests/modules/runs/application/services/milestone_program.py`

`joined(w: Wired, *seeds: CardSeed, prefix: str = PREFIX) -> None`:

- adds `seeds` to `w`'s board with `added(w, seeds)` of `wired.py`; a seed's `parent` and `blocked_by` name titles of
  `w.ids` or of earlier seeds of the same call;
- puts each new title's id into `w.ids` (the dict `wired` built; `Wired.ids` is typed `Mapping`, so the update goes
  through the dict the field holds, without loosening any type of `wired.py`);
- adds to `w.fakes.commands.directories`, as `a_board` does for its titles, the worktree under `REPO`
  (`worktree_for`) of each new card's subtask branch under `prefix` (`subtask_branch(prefix, SubtaskPlan(id, title,
  "todo"))`) and of its merged base `f"{prefix}/base-{id[:8]}"`. Without these, the suite of an added card is refused.

Its docstring states this contract. It is safe to call from an agent's phase on a lane's thread (it changes the
working directory while it runs, through `added`); one card at a time changes the board.

#### 2.3 The file's `drive`

`drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans: ReplanService | None = None,
**given)` builds `w.engine(supervisors, workflow_digests, integrations)` when `replans` is `None`, and
`w.engine(supervisors, workflow_digests, integrations, replans)` only when the caller gave one. Card 4.17 changes
what leaving it out means, and the existing tests must then get the new default; so leaving it out must not pass
`replans=None` explicitly. Its docstring names the argument.

### 3. Tests

All in `tests/modules/runs/application/services/test_milestone_engine_service.py`. Tier: **application service**
(`tests/modules/runs/application/services/`), because the behaviour is the engine service's contract over the real
board, store, git and lanes wired as `bootstrap/` wires them, with only the edges faked (agent, child processes,
clock, ids). No unit tier: the loop has no pure rule of its own (`carried_outcomes` and `supervisor_plan` have their
unit tests). No acceptance tier: nothing wires `replans` into the command line before 4.17.

Common setup: `w = a_board(a_story("A", "a1", "a2"))`; the board is changed from inside an agent's phase with
`playing(w, calls={("a1", "implement"): effect})`, whose effect runs on the lane's thread before the agent answers;
`effect = lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`. `replans=w.replans()` with no pause: a
run that waits for its board fails the test.

1. **`test_a_card_added_to_a_running_story_is_run_by_the_same_run`** (the card's test). Fresh milestone run
   `of_m(w)`, `drive(w, pre, integrations=<counting factory over w.integrations>, replans=w.replans())`. Asserts:
   - `run_rows(w) == ["started", "done"]`;
   - Integrate ran once: the integration factory was called once, and `report["integrated"]["merged"] ==
     [w.ids["A"]]`;
   - `report["completed"].count(w.ids["a3"]) == 1` and `report["completed"]` holds `a1`, `a2`, `a3`;
   - `"resumed" not in report`;
   - `len(tokens(w)) == 1`;
   - `a3` was launched once: its `implement` phase appears once in `phases(w)`.

   Why it proves the goal: round 1 builds `a1`, the watch sees `a3` before `a2` starts and the lane stops; the replan
   answers a new preflight; round 2 builds `a2` and `a3`; the next replan reads the board unchanged and answers `pre`
   itself; then the one Integrate.

2. **`test_a_cancel_after_a_replan_comments_with_the_branch_of_the_added_card`**. As test 1, with
   `steer = Steering(w)` passed as `supervisors=steer.supervisors`, and a second call
   `("a3", "explore"): lambda: steer.stop.request("cancel")` set up after `joined` added `a3` (inside the first
   effect, `w.fakes.launcher.agent.calls[(w.ids["a3"], "explore")] = ...`). Asserts `run_rows(w) == ["started",
   "canceled"]`, no Integrate (`merged_into_the_integration(w) == []`), and that `posted(w)` holds the cancel comment
   on `a3`, `compose_canceled(run_id=pre.run_id, card_id=w.ids["a3"], before_phase=<the a3 entry of
   report["stopped"]>["before_phase"], branch=branch(w, "a3"), relaunch=f"unlit run --milestone {w.ids['M']}
   --branch-prefix {PREFIX} --base-branch main").body`. Why: `a3`'s row exists only in the rows of the second round,
   so the end must read the last rows (card: "After the loop everything the end reads ... reads the last preflight
   and rows"); the same stop serves the second round.

3. **`test_a_story_run_given_replans_does_not_plan_again`**. Story run `of_a(w)` with the same effect and
   `replans=w.replans()`. Asserts `run_rows(w) == ["started", "done"]`, `"a3"` is not in `launched(w)`, and
   `report["completed"] == [w.ids["a1"], w.ids["a2"]]`. Why: a story run with `replans` does what it does today.

Every existing test of the file passes unchanged; none is edited.

### 4. Out of scope

- More edits under the engine: cancels, reorders, retitles, moves (cards 4.10, 4.10b).
- Opening stories again and the board catch-up per round (`_board_caught_up(new)`, `reroll_stale_stories` per round),
  keeping the rows of earlier rounds (rows in force as earlier rows with the new over them), carried levels in the
  report, the design's checkpoint trimming, levels (4.11, 4.12).
- The ends of `PlanRefused` and of `None` (4.14, 4.15), `run_total`, the D13 rows read from the store (4.16, 4.16b).
- Wiring `replans` in `bootstrap/` and the default of `drive` (4.17).
- `replan`'s `prepare` argument and the `board_fault_known` notice.
- Any change to `replan_service.py`, `plan_watch_service.py`, `supervise_service.py`, `lane_service.py`, the domain,
  the runstore, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml`, `tests/recordings/`.
- Nothing stored changes shape: no field, table, column, migration, event kind, run status, command, option or exit
  code.

### 5. Constraints for the planner

- Files: `unlit/modules/runs/application/services/milestone_engine_service.py`,
  `tests/modules/runs/application/services/test_milestone_engine_service.py`,
  `tests/modules/runs/application/services/milestone_program.py`, `tests/modules/runs/application/wired.py`. No new
  file.
- Size: aim at 300 changed lines (`git diff -M --numstat`, specs and plans not counted); between 300 and 400 go on and
  name the count; above 400 stop and say where it would split (card). Estimate: engine about 60, `wired.py` about 5,
  `milestone_program.py` about 20, tests about 90.
- `run` is long: the loop lives in the private coroutine (plan line 672). The coroutine takes `poster` (and builds or
  is given the watch) as new arguments; nothing else moves.
- Imports: `ReplanService` from `unlit.modules.runs.application.services.replan_service`, `PlanRefused` only if the
  code names it, `carried_outcomes` from `unlit.modules.runs.application.logic.carried_outcomes`. Check with `uv run
  xarch check --strict` that a service importing another service's class for a type is allowed (it already imports
  several).
- `xarch` guards: no `#` comments; docstrings contract only; `pass-through`; `no-duplicates` (do not copy the
  `supervise(...)` call into two branches: one call whose `watch` keyword is added only when the loop runs);
  `private-imports`; `dead-code.untested` (`joined` is reached by the tests).
- No test sleeps or reads the wall clock; ordering is by the agent's phase calls; waits at most `HANG_GUARD`.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py` (or with
  `-k`), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- Do not edit `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, nor in
  `unlit/modules/runs/application/`: `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`,
  `left_out.py`, `left_out_service.py`, `integration_service.py`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `milestone_preflight_service.py`.

### 6. Risks the planner should look at

- **A stopped outcome carried from an earlier round whose subtask has no row in the last rows.** `_comment_cancels`
  indexes `rows[story][1][subtask]`. `carried_outcomes` keeps an earlier `stopped` outcome only when its story has
  no outcome in the last round; every story of the last plan gets an outcome from `supervise`, so such an outcome's
  story is gone from the plan, and `carried_outcomes` turns it into `done`. Test 2 pins the case where the stopped
  card exists only in the last rows. If the planner finds a path where a carried `stopped` outcome reaches the end
  without a row, report it (the fix, rows in force, is 4.11's).
- **A round that ends because the watch drifted is not a pause.** Step 4 reads only `stop.requested`; the watch
  never triggers the stop. A lane stopped by the watch answers `stopped`, which must not end the loop.
- **The replan after the last round.** After a round that drove everything, the replan reads the board once more;
  unchanged, it answers `pre` itself, with no pause called. Test 1 runs with an unscripted pause, so a wait there
  fails it.
- **`w.ids` mutation from a lane thread.** `joined` updates the dict while `launched`/`phases` are read only after
  the run; `playing` keyed its calls by ids when it was called, so a call for a card added later is set on
  `CallingAgent.calls` by id.
- **Story run with `replans`.** The loop must key on `pre.run_record.config.story_id`, not on the preflight kind.

---

## Global Constraints

- Files: `unlit/modules/runs/application/services/milestone_engine_service.py`,
  `tests/modules/runs/application/services/test_milestone_engine_service.py`,
  `tests/modules/runs/application/services/milestone_program.py`, `tests/modules/runs/application/wired.py`. No new
  file.
- Size: aim at 300 changed lines (`git diff -M --numstat`, specs and plans not counted); between 300 and 400 go on and
  name the count; above 400 stop and say where it would split. This plan's estimate: about 210.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only: no history, no
  card numbers, no implementation, no comparison with `am`.
- `xarch` guards: `no-comments`, `pass-through`, `no-duplicates` (one `supervise(...)` call, its `watch` keyword added
  only when the loop runs), `private-imports`, `dead-code.untested`.
- No test sleeps or reads the wall clock; ordering is by the agent's phase calls; waits at most `HANG_GUARD`.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py` (or with
  `-k`), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite, never a whole folder, never a
  long command in the background. Wrap pytest in `timeout 600`.
- Do not edit `replan_service.py`, `plan_watch_service.py`, `supervise_service.py`, `lane_service.py`, the domain,
  the runstore, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml`, `tests/recordings/`, nor the
  application files the spec's section 5 lists.
- Every existing test of `test_milestone_engine_service.py` passes unchanged; none is edited.
- Never loosen a guard, a gate or an existing test. Temporary files only through `tempfile` or `tmp_path`.
- Never run `git stash`; never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. **A pause requested in a round after a replan.** Expected: that round's lanes park, the loop ends, the run row
   ends `stopped`, no Integrate, and the stop that took the pause is the same object the first round was given.
   Pinned by `test_a_pause_in_a_round_after_a_replan_stops_the_run_under_the_same_stop` (Task 1).
2. **A milestone run with `replans` whose board never changes.** Expected: one round, the replan answers `pre` with no
   wait, Integrate once, `done`. Pinned by the `unchanged` case of
   `test_a_round_that_changes_nothing_or_escalates_is_the_last_round` (Task 1).
3. **An escalated lane in the first round, with `replans`.** Expected: no second round, the run ends `escalated`.
   Pinned by the `escalated` case of the same test (Task 1).
4. **A card that yielded to the watch in round 1 and was built in round 2, then a cancel in round 2.** Expected: the
   report's `stopped` names only the card parked by the cancel, not the earlier yield. Pinned by the exact `stopped`
   assertion in `test_a_cancel_after_a_replan_comments_with_the_branch_of_the_added_card` (Task 1).
5. **A supervisor that takes fixed keywords, on a run with no loop.** Expected: no `watch` keyword at all for a
   milestone run without `replans` and for a story run with `replans`; `watch` in every round when the loop runs.
   Pinned by the `seen` keyword lists in `test_a_story_run_given_replans_does_not_plan_again`,
   `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` and
   `test_a_card_added_to_a_running_story_is_run_by_the_same_run` (Task 1).

---

## File Structure

- `unlit/modules/runs/application/services/milestone_engine_service.py` — the engine. Gains the constructor argument
  `replans`, the loop inside `_supervised`, and the docstrings of the class and of `run`.
- `tests/modules/runs/application/wired.py` — `Wired.engine` passes `replans` through.
- `tests/modules/runs/application/services/milestone_program.py` — new helper `joined`: adds cards to a running board
  and makes their worktrees known to the fake command runner.
- `tests/modules/runs/application/services/test_milestone_engine_service.py` — `drive` takes `replans`; a
  keyword-recording supervisor; six new tests (seven cases).

One task: the tests, the test support and the loop change together and only make sense together; a reviewer cannot
approve the support without the loop it exists for.

---

### Task 1: the engine plans again between rounds of lanes

**Files:**
- Modify: `tests/modules/runs/application/wired.py:298-314` (`Wired.engine`)
- Modify: `tests/modules/runs/application/services/milestone_program.py:14` (import) and append `joined` after
  `playing` (after line 200)
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (imports, `drive` at lines
  137-149, new helpers and tests at the end of the file)
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:1-106` (imports, class docstring,
  `__init__`), `:186-245` (`run` docstring and the `_supervised` call), `:294-315` (`_supervised`)

**Interfaces:**
- Consumes (already built, do not change):
  - `ReplanService.watch(pre: MilestonePreflight) -> PlanWatchService`
  - `ReplanService.replan(pre, watch, stop, poster, *, accepted: CardNode | None, waited: Waited, commands:
    Sequence[str], allow_no_verification: bool) -> MilestonePreflight | PlanRefused | None`
  - `carried_outcomes(earlier: Sequence[LaneOutcome], latest: Sequence[LaneOutcome], stories: Sequence[StoryPlan])
    -> list[LaneOutcome]` in `unlit/modules/runs/application/logic/carried_outcomes.py`
  - `PlanRecordService.record_plan(levels, *, root: Path, branch_prefix: str) -> dict[str, tuple[StoryRun,
    dict[str, SubtaskRun]]]`
  - `SuperviseService.supervise(plan, *, repo_dir, commands, allow_no_verification, task_digest, max_concurrent,
    stop, slots=None, watch=None) -> list[LaneOutcome]`
  - `added(w: Wired, cards: Sequence[CardSeed]) -> dict[str, str]` in `tests/modules/runs/application/wired.py`
  - `Wired.replans(pause: Pause | None = None) -> ReplanService` (no pause: a wait fails the test)
- Produces:
  - `MilestoneEngineService.__init__(..., workflow_digests, replans: ReplanService | None = None)`
  - `Wired.engine(self, supervisors=None, workflow_digests=None, integrations=None, replans: ReplanService | None =
    None) -> MilestoneEngineService`
  - `joined(w: Wired, *seeds: CardSeed, prefix: str = PREFIX) -> None` in `milestone_program.py`
  - test-file `drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans: ReplanService |
    None = None, **given) -> dict[str, Any]`

Background the engineer needs:

- A run's lanes report one `LaneOutcome` per story. A lane given a watch asks `watch.pick(subtask_id)` before each
  subtask; when the board drifted from the plan (a card was added), the pick answers `False` and the lane *yields*:
  it ends as `stopped` at that subtask, without firing the run's stop. That is why a yield must not end the loop:
  the loop only reads `stop.requested` (a real pause or cancel) and `kind == "escalated"`.
- `replan` reads the board again. With nothing changed it answers the very `pre` it was given (`new is pre`). With a
  change it answers a new `MilestonePreflight` (same `run_id`, same `resumed`) whose plan holds only the remaining
  subtasks; the engine records that plan's rows (`record_plan` writes story and subtask rows, never the run row) and
  supervises again.
- `CallingAgent` (in `milestone_program.py`) runs `calls[(card_id, phase)]` on the lane's thread right before the
  agent plays that phase. The tests add a card from inside `a1`'s `implement` phase this way.
- `Steering(w).supervisors` is a supervisor factory whose supervisor appends the stop of each `supervise` call to
  `steer.stops`; one entry per round.

- [ ] **Step 1: Pass `replans` through `Wired.engine`**

In `tests/modules/runs/application/wired.py`, replace the whole `engine` method (lines 298-314) with:

```python
    def engine(
        self, supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
        integrations: IntegrationFactory | None = None, replans: ReplanService | None = None,
    ) -> MilestoneEngineService:
        """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
        given), its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given), its
        integration made by `integrations` (`self.integrations` when none is given) and its replan `replans` (none when
        none is given)."""
        ports = self.app.ports.runs
        comments = self._comments()
        return MilestoneEngineService(
            ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
            MarkRepairService(ports.records, ports.board, ports.steps), MilestoneResumeService(ports.records), comments,
            partial(RunCommentService, comments, self.fakes.clock),
            self.supervisors if supervisors is None else supervisors,
            self.integrations if integrations is None else integrations, self.fakes.clock,
            ports.steps.workflow_digests if workflow_digests is None else workflow_digests, replans,
        )
```

`ReplanService` is already imported in `wired.py` (line 61).

- [ ] **Step 2: Add `joined` to `milestone_program.py`**

In `tests/modules/runs/application/services/milestone_program.py`, change the import on line 14 from

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, git, wired
```

to

```python
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, git, wired
```

Then insert after the function `playing` (it ends at line 200, `w.fakes.launcher.agent = CallingAgent(plays or {},
by_card)`), before `def verifying`:

```python
def joined(w: Wired, *seeds: CardSeed, prefix: str = PREFIX) -> None:
    """`seeds` added to `w`'s board as `added` adds them, a seed's `parent` and `blocked_by` naming titles of `w.ids` or
    of earlier seeds of this call; each new title's id put into `w.ids`; and the worktree under `REPO` of each new
    card's subtask branch and of its merged base, both under `prefix`, made a directory of the command runner, so a run
    may cut them. Safe to call from an agent's phase on a lane's thread while one card at a time changes the board; it
    changes the working directory while it runs."""
    new = added(w, seeds)
    ids = w.ids
    assert isinstance(ids, dict)
    ids.update(new)
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, name))
        for title, card in new.items()
        for name in (subtask_branch(prefix, SubtaskPlan(card, title, "todo")), f"{prefix}/base-{card[:8]}")
    )
```

`worktree_for`, `subtask_branch`, `SubtaskPlan`, `REPO` and `PREFIX` are already imported/defined in that file.
`Wired.ids` is typed `Mapping`; the `isinstance` check narrows it to the dict `wired` built, without changing any
type in `wired.py`.

- [ ] **Step 3: Give the test file's `drive` the `replans` argument**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, add to the imports (keep them sorted
as `ruff` wants; `ruff check --fix` may sort them):

```python
from tests.modules.runs.application.services.milestone_program import joined
```

(add `joined` to the existing `milestone_program` import list, between `integrated` and `launched`), and these new
lines in the `unlit` import block:

```python
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan
```

Replace `drive` (lines 137-149) with:

```python
def drive(
    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None,
    integrations: IntegrationFactory | None = None, workflow_digests: WorkflowDigests | None = None,
    replans: ReplanService | None = None, **given: Any,
) -> dict[str, Any]:
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors`, `integrations`,
    `workflow_digests` and, only when one is given, `replans`, with the suite `true` and `given`."""
    engine = (
        w.engine(supervisors, workflow_digests, integrations) if replans is None
        else w.engine(supervisors, workflow_digests, integrations, replans)
    )

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, **{"commands": ["true"], **given})

    return asyncio.run(whole())
```

The two calls are deliberate: leaving `replans` out must not pass `replans=None` explicitly, because a later card
changes `Wired.engine`'s default.

- [ ] **Step 4: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_milestone_engine_service.py`:

```python
UNWATCHED = ["allow_no_verification", "commands", "max_concurrent", "repo_dir", "slots", "stop", "task_digest"]
"""The keywords of a `supervise` call that hands its lanes no watch, sorted."""


class KeywordsSeen(SuperviseService):
    """A supervisor that adds the sorted keywords of each `supervise` call to `seen` before it supervises."""

    def __init__(self, graph: GraphRunner, lane: LaneService, seen: list[list[str]]) -> None:
        super().__init__(graph, lane)
        self.seen = seen

    async def supervise(self, plan: SupervisorPlan, **given: Any) -> list[LaneOutcome]:
        self.seen.append(sorted(given))
        return await super().supervise(plan, **given)


def seeing(w: Wired, seen: list[list[str]]) -> SuperviseFactory:
    """The supervisors of `w`, each adding the keywords of its calls to `seen`."""
    return lambda run, poster: KeywordsSeen(w.app.ports.runs.graph, w.lanes(run, poster), seen)


def joining_a3(w: Wired, then: Call = lambda: None) -> None:
    """While `a1` is implemented, `a3` joins the story `A`, blocked by `a2`; then `then` is called."""

    def join() -> None:
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))
        then()

    playing(w, calls={("a1", "implement"): join})


def asked_at_a3(w: Wired, steer: Steering, command: Command) -> Call:
    """A call that, made once `a3` joined, has `command` asked of the run's own stop while the agent explores `a3`."""

    def ask() -> None:
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["a3"], "explore")] = lambda: steer.stop.request(command)

    return ask


def test_a_card_added_to_a_running_story_is_run_by_the_same_run():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    pre = of_m(w)
    built: list[Run] = []
    seen: list[list[str]] = []

    report = drive(w, pre, seeing(w, seen), integrations=built_by(w, built), replans=w.replans())

    assert (run_rows(w), len(built), report["integrated"]["merged"], "resumed" in report, len(tokens(w))) == (
        ["started", "done"], 1, [w.ids["A"]], False, 1,
    )
    assert report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]
    assert phases(w).count(("a3", "implement")) == 1
    assert seen == [[*UNWATCHED, "watch"], [*UNWATCHED, "watch"]]


def test_a_cancel_after_a_replan_comments_with_the_branch_of_the_added_card():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    joining_a3(w, then=asked_at_a3(w, steer, "cancel"))
    pre = of_m(w)

    report = drive(w, pre, steer.supervisors, replans=w.replans())

    [parked] = report["stopped"]
    comment = compose_canceled(
        run_id=pre.run_id, card_id=w.ids["a3"], before_phase=parked["before_phase"], branch=branch(w, "a3"),
        relaunch=f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main",
    ).body
    assert (run_rows(w), merged_into_the_integration(w), parked["subtask"]) == (
        ["started", "canceled"], [], w.ids["a3"],
    )
    assert (w.ids["a3"], comment) in posted(w)
    assert (len(steer.stops), steer.stops[0] is steer.stops[1]) == (2, True)


def test_a_pause_in_a_round_after_a_replan_stops_the_run_under_the_same_stop():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)
    joining_a3(w, then=asked_at_a3(w, steer, "pause"))
    built: list[Run] = []

    report = drive(w, of_m(w), steer.supervisors, integrations=built_by(w, built), replans=w.replans())

    assert (run_rows(w), report["paused"], built, len(steer.stops), steer.stops[0] is steer.stops[1]) == (
        ["started", "stopped"], True, [], 2, True,
    )


@pytest.mark.parametrize("steer, status", [
    pytest.param(Steering, "done", id="unchanged"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
])
def test_a_round_that_changes_nothing_or_escalates_is_the_last_round(steer, status):
    w = a_board(a_story("A", "a1", "a2"))
    steering = steer(w)

    report = drive(w, of_m(w), steering.supervisors, replans=w.replans())

    assert (run_rows(w), report[status], len(steering.stops)) == (["started", status], True, 1)


def test_a_story_run_given_replans_does_not_plan_again():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    seen: list[list[str]] = []

    report = drive(w, of_a(w), seeing(w, seen), replans=w.replans())

    assert (run_rows(w), "a3" in launched(w), report["completed"], seen) == (
        ["started", "done"], False, [w.ids["a1"], w.ids["a2"]], [UNWATCHED],
    )


def test_a_milestone_run_without_replans_is_supervised_once_with_no_watch():
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    seen: list[list[str]] = []

    report = drive(w, of_m(w), seeing(w, seen))

    assert (run_rows(w), "a3" in launched(w), report["completed"], seen) == (
        ["started", "done"], False, [w.ids["a1"], w.ids["a2"]], [UNWATCHED],
    )
```

Also add `CardSeed` to the existing `tests.modules.runs.application.wired` import list of the file (between
`TASK_PHASES` and `Wired`). `Call`, `CallingAgent`, `Steering`, `blocked_at_the_review`, `built_by`, `branch`,
`compose_canceled`, `Command`, `Run`, `launched`, `phases`, `posted`, `run_rows`, `tokens`,
`merged_into_the_integration`, `of_a` and `of_m` are already imported or defined in the file.

Why each test proves its point:
- Test 1: round 1 builds `a1`; `a3` joins during `a1`'s `implement`; before `a2` the watch sees drift and the lane
  yields; `replan` answers a new preflight; round 2 builds `a2` and `a3`; the next replan reads the board unchanged
  and answers `pre` itself (with `w.replans()`'s unscripted pause, any wait fails the test); then Integrate once.
- Test 2: `a3`'s row exists only in round 2's rows, so the cancel comment can name its branch only if the end reads
  the last rows; `stopped` holds exactly one entry, so `a2`'s yield of round 1 is not carried as stopped.
- Tests 3-6: the Review Focus lines 1, 2, 3 and 5.

- [ ] **Step 5: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "added_to_a_running or after_a_replan or changes_nothing or given_replans or without_replans"`

Expected: every test that passes `replans=` FAILS with `TypeError: MilestoneEngineService.__init__() takes 12
positional arguments but 13 were given`; `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch`
PASSES (it pins today's behaviour).

- [ ] **Step 6: Add the constructor argument**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, add the imports (in sorted position):

```python
from unlit.modules.runs.application.logic.carried_outcomes import carried_outcomes
```

after the `bases_payload` import line, and

```python
from unlit.modules.runs.application.services.replan_service import ReplanService
```

after the `repository_upkeep_service` import line.

Replace the class docstring and `__init__` (lines 70-106) with:

```python
    """Stages 2 and 3 of a milestone run: the recorded stage under the run's lease, then the engine that drives the
    run's lanes and, at the clean end of a milestone run, its Integrate, to the run's report. Writes through
    `RunRecords` and the services it is given, with time from `Clock`; `posters` builds each run's comment poster.
    `workflow_digests` answers, for a cap (`None` for a run with no checker) and a run's task edits (`None` for a run
    with no declaration), each workflow's digest by name, and raises `InvalidWorkflowError` for edits the workflow
    refuses. Construction asks it once, with `(None, None)`, and that answer must name `task` and `integrate`: the
    first missing raises `ValueError` naming it. `replans`, when given, plans a milestone run again between rounds of
    its lanes (see `run`). Construction does nothing else."""

    def __init__(
        self,
        records: RunRecords,
        plans: PlanRecordService,
        upkeep: RepositoryUpkeepService,
        marks: MarkRepairService,
        resume: MilestoneResumeService,
        comments: CommentOutboxService,
        posters: PosterFactory,
        supervisors: SuperviseFactory,
        integrations: IntegrationFactory,
        clock: Clock,
        workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]],
        replans: ReplanService | None = None,
    ) -> None:
        unchecked = workflow_digests(None, None)
        for workflow in _WORKFLOWS:
            if workflow not in unchecked:
                raise ValueError(f"no digest given for workflow {workflow!r}")
        self._records = records
        self._plans = plans
        self._upkeep = upkeep
        self._marks = marks
        self._resume = resume
        self._comments = comments
        self._posters = posters
        self._supervisors = supervisors
        self._integrations = integrations
        self._clock = clock
        self._workflow_digests = workflow_digests
        self._replans = replans
```

- [ ] **Step 7: Run the new tests to see the loop is missing**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "added_to_a_running or after_a_replan or changes_nothing or given_replans or without_replans"`

Expected: `test_a_card_added_to_a_running_story_is_run_by_the_same_run` FAILS (`report["completed"]` lacks `a3`, and
`seen` shows one call with no `watch`); the cancel and pause tests FAIL (only one entry in `steer.stops`, so
`IndexError` or no `canceled`/`stopped` from round 2); the `unchanged`, `escalated`, story-run and no-replans cases
PASS.

- [ ] **Step 8: Write the loop**

In `run`, replace the `controlled_async` call (lines 238-245) with (one new positional argument, `poster`, after
`stop`):

```python
        outcomes, pre, rows = await self._records.controlled_async(
            self._supervised(
                pre, recorded.rows, recorded.checkpoints, supervise, stop, poster, commands=tuple(commands),
                allow_no_verification=allow_no_verification, task_digest=task_digest, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
```

Replace the whole `_supervised` method (lines 294-315) with:

```python
    async def _supervised(
        self,
        pre: MilestonePreflight,
        rows: _Rows,
        checkpoints: dict[str, RunCheckpoint] | None,
        supervise: SuperviseService,
        stop: StopSignal,
        poster: RunCommentService,
        *,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        slots: asyncio.Semaphore | None,
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows]:
        replans = self._replans if pre.run_record.config.story_id is None else None
        watch = None if replans is None else replans.watch(pre)
        watched = {} if watch is None else {"watch": watch}
        accepted = pre.milestone_card if pre.resumed is None else None
        outcomes: list[LaneOutcome] = []
        while True:
            plan = supervisor_plan(
                pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
                base_branch=pre.base_branch, checkpoints=checkpoints,
            )
            latest = await supervise.supervise(
                plan, repo_dir=pre.root, commands=commands, allow_no_verification=allow_no_verification,
                task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots, **watched,
            )
            outcomes = carried_outcomes(outcomes, latest, pre.plan.stories)
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, waited=_to_completion, commands=commands,
                allow_no_verification=allow_no_verification,
            )
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows
            rows = await _to_completion(partial(
                self._plans.record_plan, new.levels, root=new.root, branch_prefix=new.branch_prefix,
            ))
            pre, checkpoints = new, None
```

Notes for the engineer:
- `carried_outcomes([], latest, stories)` answers `latest`'s very outcomes in `latest`'s order, so a run without the
  loop reports exactly what it does today.
- `watched` is empty when the loop does not run, so `supervise` gets no `watch` keyword at all (some test supervisors
  take fixed keywords). Do not write a second `supervise(...)` call: the `no-duplicates` guard refuses it.
- `replans is None or watch is None` is one condition to a reader (the watch exists exactly when `replans` is used);
  both are named so the type checker narrows both before `replans.replan(...)`.
- `new` is `None` (a stop came during the replan) or a `PlanRefused`: the loop ends and the ends after it run as
  today. Their own ends come in later cards; nothing wires `replans` yet outside tests.
- `_to_completion` is the module's own worker-thread helper; it already matches `replan_service.Waited`.
- Nothing here writes the run row or takes/releases a lease; `replan` swaps claims under the held token itself.

- [ ] **Step 9: Run the new tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "added_to_a_running or after_a_replan or changes_nothing or given_replans or without_replans"`

Expected: 7 passed.

If the cancel test's `[parked] = report["stopped"]` fails with two entries, the round-1 yield of `a2` was carried as
`stopped`: check that `_supervised` passes the *new* `pre.plan.stories` to `carried_outcomes` (it reads `pre` after
`pre = new`). If a3's cancel comment is missing with a `KeyError`, the end is reading the first rows: check that
`run` uses the `rows` the coroutine answered (it does since the previous card: `outcomes, pre, rows = ...`).

- [ ] **Step 10: Update `run`'s docstring**

In `run`'s docstring, replace the six lines 197-202 (from `In order: the milestone's pending comments are posted`
through the end of line 202, `... before any lane is driven. The run row then ends with only its`) with:

```
        In order: the milestone's pending comments are posted (a board refusal is a warning and the run goes on); the
        stale stories are re-rolled; one comment poster is bound to the run and the lease token; the supervisor is
        built once from `pre.run_record` and that poster, and every lane runs under live control, a pause or cancel
        reaching every lane through one stop, with `commands` as a tuple, the `task` digest for the cap (`check_cap`)
        and the task edits of `pre.run_record`, and the slots `slots` when given; edits the workflow refuses raise
        `CheckpointMismatchError` as in `recorded`, before any lane is driven.

        Without `replans`, or for a story run, the lanes are supervised once and handed no watch. With `replans`, a
        milestone run's lanes are supervised in rounds, all inside one control window, by the one supervisor, under the
        one stop, poster and lease token: one watch is made from `pre` before the first round and handed to every
        round's lanes, and the milestone node of `pre` is the accepted node of every replan of a fresh run (none on a
        resume). Each round supervises the plan in force with its rows (the recorded checkpoints in the first round
        only) and carries the outcomes of the rounds before it (`carried_outcomes`). After a round the loop ends when a
        pause or a cancel was requested or an outcome escalated; otherwise `replans.replan` reads the board again with
        `commands` and `allow_no_verification`, and the loop ends when it answers the preflight in force, `None` or
        `PlanRefused`. A new preflight has its plan recorded on a worker thread (story and subtask rows only) and is in
        force for the next round. No lease is taken or released between rounds; the run row is written `started` once,
        by `recorded`, and its end once, after the loop. Everything below reads the last preflight and rows; Integrate
        runs once, after the loop, over the last plan's stories.

        The run row then ends with only its
```

so the old line 203, `status changed, the first match winning: ...`, continues the sentence unchanged right after
it. Then, in the paragraph on exceptions (lines 223-225), change `An exception of the supervisor, the lanes, the
integration factory or Integrate propagates unchanged, with no final run row and no run-end comment;` to `An exception
of the supervisor, the lanes, a replan, a watch, a plan's record, the integration factory or Integrate propagates
unchanged, with no final run row and no run-end comment;`, reflowing those lines; the rest of the paragraph stays. Keep the lines at most 120
characters (`ruff` line length) and with no `#`.

- [ ] **Step 11: Run the whole test file, ruff and xarch**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: all passed (every existing test unchanged, plus 7 new).

Run: `uv run ruff check`
Expected: `All checks passed!` (if only import order complains, run `uv run ruff check --fix` on the two edited test
files and re-run).

Run: `uv run xarch check --strict`
Expected: no violations. If `pass-through` flags `joining_a3` or `seeing`, or `no-duplicates` flags anything, fix the
code (do not loosen the guard): `seeing` builds a new object and `joining_a3` composes two calls, so neither is a
plain pass-through.

Run: `git diff -M --numstat`
Expected: total changed lines of the four files about 210, at most 300. Between 300 and 400: go on and name the count
in the commit body. Above 400: stop and report.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py \
  tests/modules/runs/application/wired.py \
  tests/modules/runs/application/services/milestone_program.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): the engine plans again between rounds of a milestone run's lanes"
```

(The card branch's commits need the `Plan-Hash` trailer the workflow gives; use the trailer the run hands you.)

---

## Self-Review

- Spec 1.1 (constructor): Step 6. 1.2 (no loop, no `watch` keyword): Step 8 (`watched`, `replans` keyed on
  `config.story_id`), tests `given_replans` and `without_replans`. 1.3 (rounds, `accepted`, checkpoints of the first
  round only, ends of the loop, `record_plan` with `_to_completion`, the answer `(outcomes, pre, rows)`, one
  supervisor/poster/stop/window/lease): Step 8; tests 1, 2, 3, 4. 1.4 (ends read the last preflight and rows,
  Integrate once, no `resumed`): already true of `run` since the previous card; tests 1 and 2. 1.5 (errors
  propagate; `_to_completion` waits for the record's thread; a stop during replan ends the loop; escalation ends
  it): Step 8 catches nothing; escalation pinned by test 4. 1.6 (docstrings): Steps 6 and 10. 2.1: Step 1. 2.2:
  Step 2. 2.3: Step 3. 3 (tests 1-3 by name): Step 4. 4 (out of scope): nothing in this plan touches the listed
  files. 5 (files, size, imports, guards): Global Constraints and Step 11. 6 (risks): carried `stopped` without a
  row is pinned by test 2's single `stopped` entry; a watch yield does not end the loop (only `stop.requested` and
  `escalated` are read); the replan after the last round runs with an unscripted pause in tests 1 and 4; `w.ids` is
  updated through the dict and calls for `a3` are set on `CallingAgent.calls` by id; the loop keys on
  `config.story_id`.
- No placeholders; every code step carries its code.
- Names: `joined`, `joining_a3`, `asked_at_a3`, `seeing`, `KeywordsSeen`, `UNWATCHED`, `drive(..., replans=...)`,
  `Wired.engine(..., replans)`, `MilestoneEngineService(..., replans)`, `_supervised(..., stop, poster, ...)` are
  used with the same names and argument orders in every step.
- Deviation from the spec, stated: test 1 asserts `report["completed"]` equals `[a1, a2, a3]` exactly (stronger than
  "count 1 and holds all three"; `carried_outcomes` puts the earlier `completed` first), and tests 1-3 additionally
  record the supervisor's keywords.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 3b07cb98 -->
