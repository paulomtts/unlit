# 2.7 runs: a merged base is built only before the story's first card

Card `dc1e4a1d`, plan card 3.7 (`docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md`,
`### Card 3.7`). Plan-Key `live-board-3/lane-base`. About 160 counted lines, code and tests together. Blocked by card
2.6 (`246c743a`, the lane asks the watch before each card), which is merged into this branch.

**Goal:** a lane builds its story's merged base only when the story's first card is next, and only when the board has
not changed.

## Inherited constraints

From the design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (branch `docs/live-board-3-spec`):

- `R-INHAND` (requirements table, line 213): a card in hand is never stopped, paused or restarted because the board
  changed. The base is not in hand before it is built, so a changed board may stop the lane before it.
- `R-CANCEL` (line 210): a subtask or story that is `canceled` or `archived` before it starts is never driven. A lane
  that the board stopped before its base drives nothing.
- Section 6.2, `S/lane_service.py` (lines 553-554): "a merged base is built only when the first remaining subtask is
  the story's first subtask, with or without a watch; before it: the stop check, then `watch.pick(None)`. A base-only
  lane asks no watch."
- Section 6.2, `S/plan_watch_service.py` (lines 531-540): `pick(None)` compares the board with the held node and names
  no subtask; when not settled it answers `False` on drift (and from then on, sticky, until `replanned`); when settled
  it answers `True` and reads nothing. A `BoardError` propagates.
- Section 6.2, `S/story_recorder_service.py` (lines 545-546): `yielded(subtask_id)` answers the `stopped` outcome
  before that subtask and writes nothing.
- Section 8.1, contract table (line 762): `LaneService.run` — "a merged base is built only before the story's first
  card, so a resumed story whose first card is finished builds none and the report's `bases` does not list it (today
  it is listed, with every tip `already_merged`)".
- Plan, "Rules for every card" (lines 45-75): gates green with the card alone; at most about 300 changed lines; no `#`
  comments; docstrings state the contract only and are updated for every method whose contract changes; tests run
  real code wired by `bootstrap/`, only edges faked, nothing added to `tests/fakes/`; no existing assertion edited;
  protected files untouched.

Where this card differs from the plan or the design, the card is right.

## Background (what is true today)

`LaneService.run` (`unlit/modules/runs/application/services/lane_service.py:163-167`) calls `_build_base` whenever the
story's root is `merged` and the story has a pending entry, before the loop over the remaining subtasks. `_build_base`
(`:204-239`) checks a triggered stop (`recorder.stopped(remaining[0].id, None)`), then builds through `BasesService`,
then `recorder.base_built(root_plan)`, after which every outcome carries the root as its `base`.

The stack layout (`unlit/modules/runs/application/logic/stack_geometry.py:76-96`, `stack_bases`) roots only the first
subtask of a story (`story.subtasks[0]`) on the story's root; every later subtask stacks on the previous subtask's
branch, whatever its status. So when the first subtask is finished, nothing still to be driven stacks on the merged
base, yet today the base is merged again on every run of the lane (on a resume: every tip `already_merged`, the base
listed in the report's `bases`).

## Behavior

All of it is in `LaneService.run`, for a story with a pending entry in `plan.planned` whose root is `merged`. Let
`remaining = remaining_subtasks(planned.story)` and `first = planned.story.subtasks[0]`.

### When the base is built

- The base is built only when `remaining` is not empty and `remaining[0].id == first.id`. This holds the same with a
  watch and without one.
- Otherwise (the story's first subtask is finished, or out of play and kept; or nothing remains) no base is built:
  `BasesService.build` is not called, no worktree of the base is cut, no verify command runs in it, the base branch is
  neither created nor given a new commit, no resolver is launched and no `bases`/`base <story>` row is written.
  `recorder.base_built` is not called, so no outcome of the lane carries a `base` (`base is None`).
- The remaining subtasks are then driven exactly as today: the first remaining one is cut from the branch the plan's
  row names as its `base_branch`, which is the previous subtask's branch.
- `plan.tips` of the blockers are still read first (a missing one still raises `KeyError` before anything is written);
  only the build is skipped.

### Before the base is built (only when it is to be built)

In this order:

1. A stop already triggered raises `LaneStopped(recorder.stopped(remaining[0].id, None))`, exactly as today; the watch
   is not asked.
2. With a watch: `watch.pick(None)`. On `False` the lane raises `LaneStopped(recorder.yielded(remaining[0].id))`:
   - the stop is not triggered;
   - nothing is built (no worktree, no merge, no verify run, no resolver), nothing is read from the board for any
     subtask, nothing is recorded (no story row, no subtask row), nothing is driven, nothing is posted;
   - the outcome is `kind="stopped"`, `subtask=<id of remaining[0]>`, `before_phase=None`, `base=None`, the story's
     planned level, no completed subtasks;
   - the mark repair at the lane's end runs, as for any `LaneStopped`; its warnings are appended to the outcome.
3. The base is built as today.

`pick(None)` answering `True` takes no subtask; the per-subtask pick of card 2.6 then follows before the first
subtask, so the first subtask is still picked by its own id (`watch.taken` holds it once driven).

A `BoardError` (or any other `Exception`) raised by `pick(None)` is handled as any other error before a subtask is in
hand: the generic handler of `run` triggers the stop for the story and raises `LaneEscalated` with no subtask and no
phase, the detail `<type name>: <message>`, the story row written `escalated` and no subtask row written. No new code
path is needed for it.

A lane given no watch asks nothing and reads nothing more than today.

### Unchanged

- The first run of a story on a merged base (its first subtask remaining): base built from the blockers' tips before
  the first subtask, resolver continuing from `plan.checkpoints[base-<story id>]`, every outcome carrying the base. The
  existing tests pin it and are not edited:
  `test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask`,
  `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base`, `test_a_failed_base_escalates_the_story_at_base`,
  `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated`,
  `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask`,
  `test_an_escalation_after_the_base_keeps_the_base_on_its_outcome`, `test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story`,
  `test_a_base_whose_resolver_a_stop_parked_posts_no_comment`.
- A story with no pending entry that must build its base alone runs `base_only` (`BaseOnlyLaneService`): it is handed
  no watch and asks none; its behavior is unchanged
  (`test_an_open_subtask_less_merged_story_runs_the_base_only_lane` stays green unedited).
- `tip` and `base` roots: nothing changes.
- Nothing stored changes shape: no new field, row kind, event kind, status, command or option.

### Docstrings

- `LaneService.run`: the paragraph "On a merged root the base is built from the blockers' tips before the first
  subtask ..." states that the base is built only when the first remaining subtask is the story's first subtask, with
  or without a watch, and that otherwise no base is built and no outcome carries one. The paragraph "Before the base
  and before each subtask, a stop already triggered ..." states that before the base, after the stop check, a given
  `watch` is asked `pick(None)`; `False` raises `LaneStopped` at the first remaining subtask with the outcome `yielded`
  answers, nothing built, read, recorded, driven or posted and the stop not triggered. The sentence "the base never
  asks it" goes. It states that a lane that builds a base alone (`base_only`) asks no watch.
- The class docstring's "building the story's merged base through `bases` first when its root is `merged`" says
  "before its first subtask, when that one is still to be driven".

## Tests

All in `tests/modules/runs/application/services/test_lane_service.py`, tier: application service test over real code
wired as `bootstrap/` wires it (`a_merged_board`, `held_lane`, real store, real board, real `git` in the sandbox
repository; only the agent launcher, the verify command runner and the clock are faked). This is the tier of every
existing lane test: the behavior is the lane's ordering of base, watch and drives against the real board, git and run
store, which only wired code shows. No test is edited.

1. **`test_a_lane_stops_before_its_merged_base_when_the_board_changed`** — the board drifted before the base, so the
   lane yields without merging or launching.
   - Arrange: `w = a_merged_board()`, `agent = playing(w)`, `stop = StopSignal()`,
     `finished = {OTHER_STORY: OTHERS_OUTCOME}`. Inside `held_lane(w)`: `finished_blockers(lane)` (so the base could be
     built), `watch = watching(lane)`, then change the board with `added(w, [CardSeed("j2", parent=J)])`.
   - Act: `lane.run(stop, finished, J, watch=watch)` raises `LaneStopped`.
   - Assert: outcome `== outcome(w, "stopped", "j1", story=J, level=1)`, its `base is None` and `before_phase is None`;
     `lane.written() == []`; `launched(w, agent) == []`; `suites(w) == []`; `worktree_of(lane, J).exists()` is false;
     `lane.root(J).branch not in branches(w)`; `(stop.triggered, stop.primary) == (False, None)`;
     `finished == {OTHER_STORY: OTHERS_OUTCOME}`; `(watch.asked, watch.taken) == (True, frozenset())`.
   - Fails today: the base is built (branch created, suite run) and `j1` is only stopped at its own pick, after the
     merge.

2. **`test_a_story_whose_first_card_is_finished_does_not_build_its_merged_base_again`** — a story resumed past its
   first card stacks on that card, the base untouched.
   - Arrange: the cards of `a_merged_board` with `j1` `done` and a second subtask
     `CardSeed("j2", parent=J, blocked_by=["j1"])`, built through `a_board_of` (the test lists the cards; the existing
     `a_merged_board` is not changed). `agent = playing(w)`, `stop = StopSignal()`,
     `finished = {OTHER_STORY: OTHERS_OUTCOME}`. Inside `held_lane(w)`: `finished_blockers(lane)`; the base branch
     `lane.root(J).branch` created as an earlier run left it (cut from `lane.tip("b")`, so building it again would add
     the merge of `a`'s tip); `j1`'s branch, the `base_branch` of `subtasks_of(w, lane.plan)["j2"]`, cut from the base
     branch with one commit of its own file; the base branch's commit recorded with `git rev-parse`.
   - Act: `tip = lane.run(stop, finished, J)` (no watch).
   - Assert: `git rev-parse <base branch>` is the recorded commit (no new commit); `worktree_of(lane, J).exists()` is
     false; `launched(w, agent) == phases("j2")`; `suites(w) == [str(<j2 row>.worktree_path)]`;
     `lane.written() == [("j2", "started"), (J, "started"), *walked("j2", "done"), (J, "done")]`;
     `holds(w, tip, <j1 branch>)` and `tip == <j2 row>.branch`; `finished[w.ids[J]] == outcome(w, "done",
     completed=["j2"], story=J, level=1)` (so `base is None`); `(stop.triggered, stop.primary) == (False, None)`.
   - Fails today: the base is merged again (a new merge commit of `a`'s tip on the base branch, its worktree cut, a
     verify run there) and the outcome carries the base.

## Review Focus

The inputs the spec implies that the two named tests do not exercise, most likely to bite first:

1. **A watch on an unchanged board.** `pick(None)` answers `True`; the base is built and `j1` is still picked by its
   own id and driven. Expected: as the first-run test, plus `watch.taken == frozenset({j1})`. Pin it with a second
   parametrized case of test 1 only if the counted lines allow (the card's budget is about 160); otherwise the
   reviewer checks it by reading the code: `pick(None)` must not replace the per-subtask pick.
2. **A stop triggered and the board changed together.** Expected: the stop check wins, `J` written `stopped`, the
   watch not asked (`watch.asked` false). The order is the same as card 2.6's per-subtask order.
3. **A `BoardError` of `pick(None)`.** Expected: `LaneEscalated` with no subtask and no phase, the stop triggered for
   `J`, `J` written `escalated`, nothing built. It rides the existing generic handler; the reviewer checks that the
   pick sits inside the `try` of `run`.
4. **A story whose first subtask is finished, with a watch.** Expected: no `pick(None)` at all (no base to build); the
   first pick is `pick(<j2>)`. A changed board then stops the lane before `j2`, with `base None`.
5. **A merged story whose first subtask is out of play.** `flatten_milestone` leaves out-of-play subtasks out of
   `planned.story.subtasks`, so `subtasks[0]` is the first live subtask, rooted on the base: the base is built. A
   canceled first subtask a run built and keeps as a link stays `subtasks[0]` and is not remaining: no base is built,
   and the next subtask stacks on its kept branch, as `stack_bases` says. The guard compares with
   `planned.story.subtasks[0]`, the list `stack_bases` roots, and nothing else.

## Out of scope

- The supervisor handing the watch to lanes and settling it on an escalation: card 2.8.
- The engine's checkpoint folding of `base-<story>` for bases an outcome carries, and the report's `bases` list: they
  follow from the outcome's `base` and change in their own cards.
- `BaseOnlyLaneService`, `BasesService`, `PlanWatchService`, `StoryRecorderService`: not edited.
- Any protected file named in the card (`domain/models.py`, `runstore/domain/`, `recorded_work.py`, `built_tree.py`,
  `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`, `integration_service.py`,
  `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`,
  `milestone_preflight_service.py`), `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `uv.lock`.

## Files

- Modify: `unlit/modules/runs/application/services/lane_service.py` (the guard in `run`, `watch` handed to
  `_build_base` and asked there after the stop check, the two docstrings).
- Modify: `tests/modules/runs/application/services/test_lane_service.py` (the two tests above, their small arrange
  helpers if any).

## Stop conditions

- An existing test fails with the new rule: stop and report it by name and failure; do not edit it.
- The change passes 300 changed lines (`git diff -M --numstat`): stop and say where it would split (the guard with
  test 2 is one card, the `pick(None)` with test 1 the other).
- The change seems to need a new stored field, event kind, status, command, option or exit code: stop and say so.

## Checks within the step

- `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
