# 4.9b runs: the engine plans again between cards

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

## 1. Observable behaviour

### 1.1 Construction

`MilestoneEngineService.__init__` takes one more argument, last, keyword or positional:
`replans: ReplanService | None = None` (card; plan line 660; design D6 line 386). Construction still reads and
writes nothing beyond the one `workflow_digests(None, None)` call it makes today. Every existing caller, which passes
eleven arguments, builds an engine with `replans=None`.

### 1.2 The run without the loop

`run` behaves exactly as today, call for call and write for write, when either holds:

- the engine was built with `replans=None`; or
- `pre.run_record.config.story_id` is not `None` (a story run), whatever `replans` is.

In both cases the lanes are supervised exactly once, and `SuperviseService.supervise` is called with the same
arguments as today: **no `watch` keyword is passed** (some test supervisors take fixed keywords), `replans.watch` is
never called and `replans.replan` is never called (card: "Without `replans`, or for a story run, `run` does exactly
what it does today"; design D6).

### 1.3 The run with the loop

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

### 1.4 The ends, after the loop

Everything after `controlled_async` returns reads the last preflight and the last rows, unchanged in order and in
form from today: the completed list and warnings from the carried outcomes, `bases_payload(outcomes)`, the total
`sum(len(story.subtasks) for story in pre.plan.stories)` of the last plan, the cancel comments (`_comment_cancels`
reads the last rows), the escalated and paused ends, and Integrate. Integrate runs once, over the last plan's
stories, at the end, never between rounds.

The report of a fresh run has no `resumed` key, also when it planned again: `replan` answers `pre` with every field
but `milestone_card`, `plan`, `levels`, `tips`, `warnings` and `keys` kept, so `resumed` stays `None`
(`replan_service.py:124-126`).

### 1.5 Error paths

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

### 1.6 Docstrings

- `run`'s docstring states the loop of 1.3 (the rounds, what ends the loop, `accepted`, the checkpoints of the first
  round only, the one supervisor, poster, stop, control window and lease, the run row written once before and once
  after, the ends reading the last preflight and rows, Integrate once) and that without `replans`, or for a story
  run, the lanes are supervised once with no watch. Contract only: no history, no card numbers, no implementation.
- The class docstring names the optional `replans`.

## 2. Test support

### 2.1 `tests/modules/runs/application/wired.py`

`Wired.engine(self, supervisors=None, workflow_digests=None, integrations=None, replans: ReplanService | None =
None)`: the new argument last, handed to `MilestoneEngineService` as its last argument. Its docstring names it.
`ReplanService` is already imported there (`Wired.replans`, line 272).

### 2.2 `tests/modules/runs/application/services/milestone_program.py`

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

### 2.3 The file's `drive`

`drive(w, pre, supervisors=None, integrations=None, workflow_digests=None, replans: ReplanService | None = None,
**given)` builds `w.engine(supervisors, workflow_digests, integrations)` when `replans` is `None`, and
`w.engine(supervisors, workflow_digests, integrations, replans)` only when the caller gave one. Card 4.17 changes
what leaving it out means, and the existing tests must then get the new default; so leaving it out must not pass
`replans=None` explicitly. Its docstring names the argument.

## 3. Tests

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

## 4. Out of scope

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

## 5. Constraints for the planner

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

## 6. Risks the planner should look at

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
