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

---

# 2.7 runs: a merged base is built only before the story's first card — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a lane builds its story's merged base only when the story's first card is next, and only when the board has
not changed.

**Architecture:** all of it is in `LaneService.run` and its private `_build_base`
(`unlit/modules/runs/application/services/lane_service.py`). Task 1 adds the guard that skips the build when the first
remaining subtask is not `planned.story.subtasks[0]`. Task 2 hands `watch` to `_build_base` and asks `watch.pick(None)`
there, after the stop check and before the build. Tests are application service tests over real wired code in
`tests/modules/runs/application/services/test_lane_service.py`.

**Tech Stack:** Python 3.13, pytest, real `git` in the sandbox repository, `uv`.

**Spec:** `docs/superpowers/specs/2-7-runs-a-merged-base-dc1e4a1d.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, all green after each task.
- At most about 300 changed lines (`git diff -M --numstat`); this plan is about 150.
- No `#` comments in `unlit/` or `tests/` (tool directives stay).
- Docstrings state the contract only; update every docstring whose contract changes.
- Tests run real code wired by `bootstrap/`; only edges faked; nothing added to `tests/fakes/`.
- No existing test or assertion is edited. If an existing test fails with the new rule: stop and report it by name.
- Do not edit `BaseOnlyLaneService`, `BasesService`, `PlanWatchService`, `StoryRecorderService`, or any protected file
  named in the spec's "Out of scope".
- Nothing stored changes shape: no new field, row kind, event kind, status, command or option.
- Temporary files only via `tmp_path`/`tempfile`; never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Lines at most 140 characters (`ruff.toml` `line-length`); docstrings in this file wrap at 120.

## Review Focus

1. **A watch on an unchanged board.** `pick(None)` answers `True`; the base is built and `j1` is still picked by its own
   id and driven, `watch.taken == {j1}`. Pinned in Task 2 (parametrized case "an unchanged board builds the base").
2. **A stop triggered and the board changed together.** The stop check wins: `J` written `stopped`, `watch.asked`
   false, nothing built. Pinned in Task 2 (parametrized case "a triggered stop wins over a changed board").
3. **A `BoardError` of `pick(None)`.** `LaneEscalated` with no subtask, no phase, no base; stop triggered for `J`; `J`
   written `escalated`; nothing built. Pinned in Task 2
   (`test_a_board_error_of_the_pick_before_the_base_escalates_the_story_with_no_subtask`).
4. **A story whose first subtask is finished, with a watch.** No `pick(None)` at all; the first pick is `pick(j2)`. A
   `True` of `pick(None)` leaves no trace, so this is not observable apart from the per-subtask pick; the reviewer
   checks by reading that the `pick(None)` lives inside `_build_base`, which the guard skips.
5. **A merged story whose first subtask is out of play.** The guard compares with `planned.story.subtasks[0]` (the list
   `stack_bases` roots) and nothing else; the reviewer checks the guard reads exactly that.

---

### Task 1: the base is built only when the story's first subtask is still to be driven

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py:41-42` (class docstring), `:97-102` (`run`
  docstring paragraph), `:163` (the guard)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (append one test at the end of the file)

**Interfaces:**
- Consumes (all already in the test module): `a_board_of(cards) -> Wired`, `CardSeed(title, parent=, blocked_by=,
  status=)`, `playing(w) -> CallingAgent`, `held_lane(w)` (context manager yielding `HeldLane`),
  `finished_blockers(lane)`, `subtasks_of(w, plan) -> dict[str, SubtaskRun]` (title → planned row, with `.branch`,
  `.base_branch`, `.worktree_path`), `lane.root(story) -> RootPlan` (`.branch`), `lane.tip(story) -> str`,
  `git(repository, *args) -> str`, `worktree_of(lane, story) -> Path`, `launched(w, agent)`, `phases(subtask)`,
  `suites(w) -> list[str]`, `walked(subtask, status)`, `holds(w, branch, *tips) -> bool`,
  `outcome(w, kind, subtask=None, completed=(), *, story, level, **fields) -> LaneOutcome`, constants `J`,
  `CLOSED_MERGED`, `DONE_STORY`, `OTHER_STORY`, `OTHERS_OUTCOME`.
- Produces: `LaneService.run` skips `_build_base` unless
  `remaining and remaining[0].id == planned.story.subtasks[0].id`. Signature unchanged.

- [ ] **Step 1: Write the failing test**

Append to the end of `tests/modules/runs/application/services/test_lane_service.py`:

```python


def test_a_story_whose_first_card_is_finished_does_not_build_its_merged_base_again():
    w = a_board_of([
        CardSeed("M"),
        CardSeed("b", parent="M", status="done"), CardSeed("b1", parent="b", status="done"),
        CardSeed("a", parent="M"), CardSeed("a1", parent="a"),
        CardSeed(J, parent="M", blocked_by=["b", "a"]), CardSeed("j1", parent=J, status="done"),
        CardSeed("j2", parent=J, blocked_by=["j1"]),
        CardSeed(CLOSED_MERGED, parent="M", blocked_by=["b", "a"], status="done"),
        CardSeed(DONE_STORY, parent="M", blocked_by=["a"], status="done"), CardSeed("d1", parent=DONE_STORY, status="done"),
    ])
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        base = lane.root(J).branch
        joined = subtasks_of(w, lane.plan)["j2"]
        git(w.repository, "branch", base, lane.tip("b"))
        git(w.repository, "checkout", "-q", "-b", joined.base_branch, base)
        (w.repository / "j1.txt").write_text("j1\n", encoding="utf-8")
        git(w.repository, "add", "--all")
        git(w.repository, "commit", "-q", "-m", "finish j1")
        git(w.repository, "checkout", "-q", "main")
        built = git(w.repository, "rev-parse", base)
        tip = lane.run(stop, finished, J)

    assert git(w.repository, "rev-parse", base) == built
    assert not worktree_of(lane, J).exists()
    assert launched(w, agent) == phases("j2")
    assert suites(w) == [str(joined.worktree_path)]
    assert lane.written() == [("j2", "started"), (J, "started"), *walked("j2", "done"), (J, "done")]
    assert holds(w, tip, joined.base_branch) and tip == joined.branch
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[J]: outcome(w, "done", completed=["j2"], story=J, level=1)}
    assert (stop.triggered, stop.primary) == (False, None)
```

Why this arrange: the base branch is created from `b`'s tip only, as an earlier run left it, so building the base
again would add a merge commit of `a`'s tip to it; `j1`'s branch (the `base_branch` of `j2`'s planned row) is cut from
the base with one commit, so `j2` can be cut from it.

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py::test_a_story_whose_first_card_is_finished_does_not_build_its_merged_base_again`
Expected: FAIL at `assert git(w.repository, "rev-parse", base) == built` (today the base is merged again: a new
merge commit, its worktree cut, a verify run there, and the outcome carries the base).

- [ ] **Step 3: Write the guard**

In `unlit/modules/runs/application/services/lane_service.py`, method `run`, replace:

```python
                if root_plan.kind == "merged":
```

with:

```python
                if root_plan.kind == "merged" and remaining and remaining[0].id == planned.story.subtasks[0].id:
```

(`remaining` and `planned` are already bound above it; `plan.tips` of the blockers are still read first, at the top of
`run`, so a missing tip still raises `KeyError` before anything is written.)

- [ ] **Step 4: Update the class docstring**

Replace:

```python
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` first when its root is `merged`, and answers the story's tip.
```

with:

```python
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` before its first subtask, when that one is still to be driven and its root is `merged`, and
    answers the story's tip.
```

- [ ] **Step 5: Update the `run` docstring's base paragraph**

Replace:

```python
        On a merged root the base is built from the blockers' tips before the first subtask, its resolver continuing
        from `plan.checkpoints[base-<story id>]` when the plan holds one; once built, every outcome carries the root as
        its base. A failed base leaves the stop as it was, records the story `escalated`, posts the base-failed comment
        on the story card (the base's branch and the failure's detail), then raises `LaneEscalated` with no subtask,
        `failed_phase="base"`, the failure's detail and the comment's warnings after the recorder's. A base
        whose resolver a stop parked raises `LaneStopped` with no subtask, the stop left as it was and no comment posted.
```

with:

```python
        On a merged root the base is built from the blockers' tips before the first subtask, and only when the first
        remaining subtask is the story's first subtask, with or without a `watch`; its resolver continues from
        `plan.checkpoints[base-<story id>]` when the plan holds one, and once built, every outcome carries the root as
        its base. Otherwise no base is built and no outcome carries one, and the first remaining subtask is cut from
        the branch its planned row names. A failed base leaves the stop as it was, records the story `escalated`,
        posts the base-failed comment on the story card (the base's branch and the failure's detail), then raises
        `LaneEscalated` with no subtask, `failed_phase="base"`, the failure's detail and the comment's warnings after
        the recorder's. A base whose resolver a stop parked raises `LaneStopped` with no subtask, the stop left as it
        was and no comment posted.
```

- [ ] **Step 6: Run the test file to verify it passes and nothing else broke**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
Expected: all PASS (the existing merged-base tests, e.g.
`test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask`, stay green unedited, since their
first subtask `j1` is remaining).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a lane builds its merged base only before the story's first card"
```

---

### Task 2: the watch is asked `pick(None)` before the base, after the stop check

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (`run`: the `_build_base` call; `run` docstring
  paragraph "Before the base and before each subtask ..."; `_build_base`: new `watch` keyword and the pick)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (append three tests at the end of the file)

**Interfaces:**
- Consumes: Task 1's guard; `PlanWatchService.pick(subtask_id: str | None) -> bool`, `.asked: bool`,
  `.taken: frozenset[str]`; `StoryRecorderService.yielded(subtask_id: str) -> LaneOutcome`; test helpers
  `watching(lane) -> PlanWatchService`, `added(w, [CardSeed(...)])`, `deleted(w, title)`, `branches(w) -> list[str]`,
  `JOINED` (what the lane of `J` writes after its base is built), `a_merged_board()`, `BoardError`, plus those listed
  in Task 1.
- Produces: `LaneService._build_base(..., stop: StopSignal, watch: PlanWatchService | None) -> None` (private); public
  `LaneService.run` signature unchanged.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_lane_service.py`:

```python


def test_a_lane_stops_before_its_merged_base_when_the_board_changed():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        added(w, [CardSeed("j2", parent=J)])
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished, J, watch=watch)

    assert caught.value.outcome == outcome(w, "stopped", "j1", story=J, level=1)
    assert (caught.value.outcome.base, caught.value.outcome.before_phase) == (None, None)
    assert lane.written() == []
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
    assert (watch.asked, watch.taken) == (True, frozenset())


@pytest.mark.parametrize("stopping, written, triggered, taken", [
    pytest.param(False, JOINED, (False, None), ("j1",), id="an unchanged board builds the base"),
    pytest.param(True, [(J, "stopped")], (True, OTHER_STORY), (), id="a triggered stop wins over a changed board"),
])
def test_the_watch_is_asked_before_the_merged_base_after_the_stop(stopping, written, triggered, taken):
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()
    if stopping:
        stop.trigger(OTHER_STORY)

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        if stopping:
            added(w, [CardSeed("j2", parent=J)])
        with pytest.raises(LaneStopped) if stopping else contextlib.nullcontext():
            lane.run(stop, {}, J, watch=watch)

    assert lane.written() == written
    assert launched(w, agent) == ([] if stopping else phases("j1"))
    assert (lane.root(J).branch in branches(w)) is not stopping
    assert (stop.triggered, stop.primary) == triggered
    assert (watch.asked, watch.taken) == (False, frozenset(w.ids[each] for each in taken))


def test_a_board_error_of_the_pick_before_the_base_escalates_the_story_with_no_subtask():
    w = a_merged_board()
    agent = playing(w)
    stop = StopSignal()

    with held_lane(w) as lane:
        finished_blockers(lane)
        watch = watching(lane)
        deleted(w, "M")
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, {}, J, watch=watch)

    ended = caught.value.outcome
    assert (ended.kind, ended.subtask, ended.failed_phase, ended.base) == ("escalated", None, None, None)
    assert str(ended.detail).startswith("BoardError: ")
    assert isinstance(caught.value.__cause__, BoardError)
    assert lane.written() == [(J, "escalated")]
    assert (launched(w, agent), suites(w), worktree_of(lane, J).exists()) == ([], [], False)
    assert lane.root(J).branch not in branches(w)
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
```

- [ ] **Step 2: Run the tests to verify which fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "before_its_merged_base_when_the_board_changed or asked_before_the_merged_base or pick_before_the_base"`
Expected:
- `test_a_lane_stops_before_its_merged_base_when_the_board_changed` FAILS (today the base is built, a suite runs in its
  worktree, and `j1` is only stopped at its own pick after the merge).
- `test_a_board_error_of_the_pick_before_the_base_escalates_the_story_with_no_subtask` FAILS (today the base is built
  and the `BoardError` comes from `pick(j1)`, so `ended.subtask` is `j1`).
- Both cases of `test_the_watch_is_asked_before_the_merged_base_after_the_stop` already PASS: they pin the order (the
  stop check before any pick, and `pick(None)` not replacing the per-subtask pick) so the implementation cannot break
  it.

- [ ] **Step 3: Ask the watch in `_build_base`**

In `unlit/modules/runs/application/services/lane_service.py`, in `run`, replace:

```python
                    self._build_base(
                        recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, stop=stop,
                    )
```

with:

```python
                    self._build_base(
                        recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, stop=stop, watch=watch,
                    )
```

In `_build_base`, replace:

```python
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(remaining[0].id, None))
```

with:

```python
        stop: StopSignal,
        watch: PlanWatchService | None,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(remaining[0].id, None))
        if watch is not None and not watch.pick(None):
            raise LaneStopped(recorder.yielded(remaining[0].id))
```

The call sits inside the inner `try` of `run`, so a `BoardError` of `pick(None)` reaches the generic `except Exception`
handler with `current is None`: stop triggered for the story, `LaneEscalated` with no subtask and no phase, no subtask
row written. No new handler is needed. `PlanWatchService` is already imported.

- [ ] **Step 4: Update the `run` docstring's stop-and-watch paragraph**

Replace:

```python
        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. Then,
        before each subtask and before any card is read, a given `watch` is asked `pick` with the subtask's id; the base
        never asks it, a lane given no `watch` reads nothing more, and a subtask once driven is never shown to it. A
        `False` raises `LaneStopped` at that subtask with the outcome `yielded` answers, no phase, nothing read,
        recorded, driven or posted for it and the stop not triggered; a `BoardError` of the pick is handled as any other
        error in hand at that subtask. For each remaining subtask in order, its card and its story's card are read from
```

with:

```python
        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. Then,
        before the base, a given `watch` is asked `pick(None)`: a `False` raises `LaneStopped` at the first remaining
        subtask with the outcome `yielded` answers, nothing built, read, recorded, driven or posted and the stop not
        triggered; a `BoardError` of that pick is handled as any other error before a subtask is in hand. Before each
        subtask and before any card is read, a given `watch` is asked `pick` with the subtask's id; a lane given no
        `watch` reads nothing more, a subtask once driven is never shown to it, and a story whose merged base is built
        alone by `base_only` asks no watch. A `False` raises `LaneStopped` at that subtask with the outcome `yielded`
        answers, no phase, nothing read, recorded, driven or posted for it and the stop not triggered; a `BoardError`
        of the pick is handled as any other error in hand at that subtask. For each remaining subtask in order, its
        card and its story's card are read from
```

(The next existing line, beginning `` `board`, the subtask is recorded `started` ``, stays as it is.)

- [ ] **Step 5: Run the test file to verify everything passes**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
Expected: all PASS, including the 2.6 watch tests and every existing merged-base test, unedited.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

Run: `git diff -M --numstat HEAD~2` (counting Task 1 too)
Expected: well under 300 changed lines in code and tests.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a lane asks the watch before its merged base and stops when the board changed"
```

---

## Self-review against the spec

- When the base is built (guard on `planned.story.subtasks[0]`, with or without a watch): Task 1 Step 3; test 2 of the
  spec in Task 1 Step 1.
- No base otherwise, no `base` on outcomes, `plan.tips` still read first: Task 1 Step 3 (guard only around the build).
- Before the base: stop check first (unchanged), then `pick(None)`, `False` → `LaneStopped(recorder.yielded(...))`:
  Task 2 Step 3; test 1 of the spec in Task 2 Step 1.
- `pick(None)` `True` does not replace the per-subtask pick: Task 2 parametrized case 1 (`watch.taken == {j1}`).
- `BoardError` of `pick(None)` through the generic handler: Task 2 Step 3 note, pinned by the third Task 2 test.
- No watch → nothing more read: unchanged code path (`watch is not None` check); existing
  `test_a_lane_with_no_watch_reads_nothing_more_than_before` stays green.
- Base-only lane unchanged: not touched; `test_an_open_subtask_less_merged_story_runs_the_base_only_lane` stays green.
- Docstrings: class docstring (Task 1 Step 4), base paragraph (Task 1 Step 5), stop/watch paragraph with "the base never
  asks it" removed and the `base_only` sentence added (Task 2 Step 4).
- Out of scope respected: only `lane_service.py` and `test_lane_service.py` change.
- The arranges of all four new tests were run once against the code before and with the change (then reverted): they
  fail and pass as the steps say.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 6a0e4f46 -->
