# 4.18 tests: renames, merged bases and a cancellation over whole runs — design spec

Card `3da7ffb3` (plan card 4.16 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, l.846). Kind: behavior, tests only. Plan-Key `live-board-3/whole-runs`. Estimate about 200
counted lines. After card 4.17 (`dde405f9`), which made every `w.milestone_runs()` carry the wired replan.

## 1. Goal

Three things that only a whole milestone run shows get a test over `w.milestone_runs()`, wired as `bootstrap/` wires
it:

1. a card renamed while it is built keeps the branch it was built on, and the next card stacks on that branch after
   a replan;
2. a story on a merged base that is planned again does not build its base a second time;
3. a cancellation of the run's task that arrives while a write of a replan is under way waits for that write before
   the hold (the lease) is released.

No file of `unlit/` changes. The only file is
`tests/modules/runs/application/services/test_milestone_run_service.py`.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-BRANCH`: the branch of a card this run built or began is the branch its row records. | design `2026-12-28-live-board-3-design.md` l.217 |
| `R-CONTROL`: lease, heartbeat and control window are never interrupted by a replan; a pause, a cancel or an escalation wins over a replan; the run row stays `started` from start to end. | design l.224 |
| `R-SAME`: no event kind, run status, command, exit code or stored field changes. | design l.228 |
| §9 "Rename a finished card": nothing happens; the cards after it keep stacking on its branch. | design l.820 |
| §9 "Add a subtask, chained after the last one": cards in hand finish, then the run plans again and builds the new card. | design l.795 |
| §9 "Add a subtask and forget to chain it": no new card starts; the milestone card gets a comment with the shape error. | design l.796 |
| §6.3 "Lanes side by side, and merged bases": a story on a merged base whose first card is finished does not build the base again. | design l.695-700 |
| §6.3 "Pause, cancel, kill", *A cancellation of the run's task*: the pause and the two reads let it through at once; every write of the replan is awaited to its end first (`waited`), so the hold is released only when no thread of the run still writes. | design l.712 ff. |
| §6.3 "A store or a board that refuses around a replan": the refusal comment is queued through the store and posted through the poster. | design l.655 ff. |
| `ReplanService.replan` contract: the writes are the claim swap `records.reclaim(token, keys)`, the preparation inside `board.write_lock(root)`, the notices, and the refusal comment via `poster.post`, each in one `waited` call. | `unlit/modules/runs/application/services/replan_service.py` l.84-179 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. Observable behavior the tests pin

### 3.1 A rename while the card is built (T1)

Board `a_board(a_story("A", "a1", "a2"))`. While the agent of `("a1", "implement")` works, one effect, on that
lane's thread, first gives `a1` the title `a1 renamed` (`retitled(w, "a1", "a1 renamed")` of `wired.py`), then adds
`a3` under `A`, blocked by `a2` (`joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))` of
`milestone_program.py`). `w.ids` keeps the title `a1`, so `branch(w, "a1")` is the branch derived from the old title.

The run must:

- B1. end `done`, with `report["completed"]` holding the ids of `a1`, `a2` and `a3` (order as the report gives it;
  the planner confirms the order by reading the run's report code before fixing it in the assertion);
- B2. launch each of `a1`, `a2`, `a3` once: `launched(w) == ["a1", "a2", "a3"]` and
  `phases(w).count(("a1", "implement")) == 1`;
- B3. record `branch(w, "a1")` (the old-title branch) as the base of `a2`: `dict(driven(w))["a2"] == branch(w, "a1")`
  (`R-BRANCH`), and `branch(w, "a2")` as the base of `a3`;
- B4. cut no branch for the new title: `git(REPO, "branch", "--list", f"{PREFIX}/task-a1-renamed-*")` is empty.

### 3.2 A story on a merged base planned again (T2)

Board `two_stories_and_their_dependent()`: `A` (`a1`, `a2`), `B` (`b1`), `C` (`c1`) blocked by `A` and `B`; `C` runs on
the merged base `base(w, "C")`, cut from `A`'s tip with `B`'s tip merged in (`bases_service.py` l.55-118: one merge
per tip after the first, then one suite in the base's worktree). While the agent of `("c1", "implement")` works, one
effect records `git(REPO, "rev-parse", base(w, "C"))` and then adds `c2` under `C`, blocked by `c1`
(`joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))`). The replan happens at `C`'s next pick, after `c1`
ended.

The run must:

- B5. end `done` with `report["bases"] == [the_base_of_c(w)]`;
- B6. launch `c1` and `c2` once each (`phases(w).count(("c1", "implement")) == phases(w).count(("c2", "implement")) == 1`);
- B7. base `c1` on `base(w, "C")` and `c2` on `branch(w, "c1")` (via `driven(w)`);
- B8. build the base once: `git(REPO, "rev-list", "--merges", "--count", f"main..{base(w, 'C')}")` is `1`; the base's
  tip at the end equals the tip the effect recorded; and the suite ran once in the base's worktree:
  `suites(w).count(str(worktree_for(REPO, base(w, "C")))) == 1`.

### 3.3 A cancellation during a write of a replan (T3)

`a_board_held_in(where, monkeypatch)` gains three places. For each, the board is `a_board(a_story("A", "a1"))`, and
the effect of `("a1", "implement")` (through `playing(w, calls=...)`) adds `a3` under `A`:

| `where` | Effect while `a1` is implemented | The held call | `when` of `Held` |
|---|---|---|---|
| `the claim swap` | `joined(w, CardSeed("a3", parent="A", blocked_by=["a1"]))` | `w.app.ports.runs.records.reclaim`, wrapped with `held.before` | `a3` is in `w.ids` |
| `the preparation` | same as above | `w.app.ports.runs.board.write_lock`, wrapped with `held.before` (the hold is in the call that returns the context manager, before the lock is entered) | `a3` is in `w.ids` and `records.reclaim` has returned at least once since (a second wrapper around `reclaim` sets a flag after the real call) |
| `the refusal comment` | `joined(w, CardSeed("a3", parent="A"))`, unchained, so the replan's read is refused with a shape error (§9 l.796) | `w.app.ports.runs.board.comment_add`, wrapped with `held.before` | the card is `w.ids["M"]` and `a3` is in `w.ids` |

All three calls are made on a worker thread inside one `waited` call of `ReplanService.replan`. The `when` must hold
for the replan's call and for no earlier call: a mark the lane writes for `a1` takes the board's write lock after the
join and before the replan, which is why `the preparation` waits for the swap; the start flush posts nothing on `M`
on this board and the run-end comment never comes, which is why `the refusal comment` needs only the join.

`test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released`, placed right after
`test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released` and in its shape, parametrized
over the three places (ids = the place names), must show:

- B9. while the write is held, 100 turns of the loop after `task.cancel()`: the task is not done and there is one
  lease row (`(task.done(), len(lease_rows(w))) == (False, 1)`);
- B10. once `held.go` is set: awaiting the task raises `asyncio.CancelledError`, `held.released == [True]`,
  `lease_rows(w) == []`, and `run_rows(w) == ["started"]` (the run row stays `started`, `R-CONTROL`, as in the
  existing case `the re-roll`).

Nothing in the three cases awaits the replan's pause: the cancellation reaches the task before the read ends, so the
default `unscripted` pause would fail the test if it were reached.

### 3.4 Helpers of the file

- H1. `run_milestone(w, supervisors=None, *, replans=..., **overrides)` and
  `resume_milestone(w, supervisors=None, *, run=None, replans=..., **overrides)` take a keyword `replans`
  (`ReplanService | None | Literal["wired"]`, default `"wired"`), handed to `w.milestone_runs(supervisors, replans)`.
  With no `replans` given every existing call builds what it builds today (the wired replan). Each docstring says
  what `replans` means. Story S6 uses it to script the wait; no test of this card needs it.
- H2. `a_board_held_in`'s docstring names the three new places and that each holds the write of the replan the join
  of `a3` causes.
- H3. Imports added as needed: `CardSeed` and `retitled` from `tests.modules.runs.application.wired`; `joined` from
  `milestone_program`; `ReplanService` for the annotation; `Literal` into the `typing` import. `worktree_for`,
  `suites`, `base`, `branch`, `driven`, `the_base_of_c` exist already.

### 3.5 Error paths

- E1. Any test of §4 that fails against the current `unlit/` is a defect of an earlier card: stop, report the test
  and what it shows, edit nothing in `unlit/`.
- E2. An assertion that fails only on an incidental shape (the order of `completed`, the exact row list) is checked
  against the code first; if the code's answer is the contract the design states, the assertion takes the code's
  answer; if it contradicts the design, it is E1.
- E3. A held call never reached makes `held.entered.wait(HANG_GUARD)` false and the test fails on its assert, never
  hangs.

## 4. Tests

| # | Test | Tier | Why this tier |
|---|---|---|---|
| T1 | `test_a_card_renamed_while_it_is_built_keeps_its_branch_for_the_next_card_after_a_replan` (B1-B4) | Service, application, wired (`test_milestone_run_service.py`) | The branch a renamed card keeps is only visible once the walk, the replan, the plan rows and git work together in one run. |
| T2 | `test_a_story_on_a_merged_base_is_planned_again_without_building_its_base_twice` (B5-B8) | same | Building the base once across two rounds needs the lanes, the base build, the replan and git together. |
| T3 | `test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released[the claim swap / the preparation / the refusal comment]` (B9-B10) | same, async through `run_async` | The lease release order is a property of the whole run's task and its `waited` threads; a unit of `ReplanService` cannot show the lease. |
| T4 | Every existing test of the file, unchanged, including `test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks` and `test_a_cancel_during_a_call_under_the_hold...`, whose parameters stay as they are. | same | Proves H1 changed no default. |

Test rules: board changes only from inside an agent's phase, one card at a time; no sleep, no wall clock; waits only
through `Held` and `HANG_GUARD`; `asyncio.sleep(0)` turns as in the existing cancel test.

## 5. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `wired.py`, `milestone_program.py`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`.
- The pause of the replan scripted through `w.replans(pause)`: story S6's tests use H1's argument.
- The re-roll, start-flush, fetch and run-end places of `a_board_held_in` and `test_the_loop_keeps_turning...`: no new
  parameter there.
- A rename of a card not yet started, cards renamed after the run ended, board runs: other cards.

## 6. Plan hand-off

One task, one file, about 150-200 lines:

1. H1 (the `replans` keyword of `run_milestone` and `resume_milestone`) and H3 imports.
2. T1, then T2, each after the existing merged-base tests (after `test_a_resume_reuses_the_interrupted_runs_merged_base`
   or near the replan-free tests; free placement).
3. `a_board_held_in` gains the three places (H2), then T3 beside the existing cancel test.
4. Run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`,
   `uv run ruff check`, `uv run xarch check --strict`; check `git diff -M --numstat` (stop above 400).
