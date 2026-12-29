# 4.18 tests: renames, merged bases and a cancellation over whole runs — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin three behaviors of a whole milestone run with a replan (a renamed card keeps its branch, a merged base
is built once across two rounds, a cancellation waits for a replan's write before the lease goes) in
`tests/modules/runs/application/services/test_milestone_run_service.py`.

**Architecture:** Tests only. Every test runs `w.milestone_runs()` as `bootstrap/` wires it (the wired replan is
the default since card 4.17); the board changes only from inside an agent's phase (`playing(w, calls=...)`); the
write under test is held with the existing `Held` of `milestone_program.py`. `run_milestone` and `resume_milestone`
gain a keyword `replans` (default `"wired"`), used by no test of this card. No file of `unlit/` changes.

**Tech Stack:** Python 3.13, pytest, asyncio, real git, the wired program of `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/4-18-tests-renames-3da7ffb3.md` (copied in full below).

## Global Constraints

- The only file that changes: `tests/modules/runs/application/services/test_milestone_run_service.py`.
- No file of `unlit/`, `tests/fakes/`, `wired.py`, `milestone_program.py`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/` changes.
- No `#` comments; docstrings state the contract only.
- No sleep, no wall clock; waits only through `Held` and `HANG_GUARD`; `asyncio.sleep(0)` turns as in the existing
  cancel test.
- Never loosen or edit an existing assertion; every existing test of the file stays as it is (T4).
- Stop above 400 changed lines (`git diff -M --numstat`).
- A new test that fails against the current `unlit/` is a defect of an earlier card (E1): stop, report the test and
  what it shows, edit nothing in `unlit/`. An assertion that fails only on an incidental shape is checked against the
  code first (E2).
- Line length 140 (`ruff.toml`).
- STEP LIMIT: run only the one test file, never the whole suite or whole folders; never start a long command in the
  background and wait for it.

## Review Focus

1. A rename that the replan reads could make the preparation rewrite `a1`'s row with the new title's branch, so `a2`
   or `a3` stacks on a branch that was never cut: pinned by T1's `driven(w)` list and the empty
   `task-a1-renamed-*` branch list, and by `git merge-base --is-ancestor branch(a1) branch(a3)` (the work of `a1`
   really is under `a3`).
2. A rename could make the run think `a1` is a new card and build it again: pinned by T1's
   `phases(w).count(("a1", "implement")) == 1` and `launched(w)`.
3. A second round of a story on a merged base could cut the base again (a second merge, a moved tip, a second suite
   in the base's worktree): pinned by T2's merge count, tip equality and suite count.
4. A second round could list the merged base twice in the report: pinned by T2's `report["bases"] == [the_base_of_c(w)]`.
5. A cancellation that arrives while a replan's write is on its worker thread could release the lease while that
   thread still writes, or mark the run row `canceled`: pinned by T3's `(False, 1)` while held, and `lease_rows(w) == []`,
   `run_rows(w) == ["started"]` after.

---

## The spec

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

---

## File structure

- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`
  - imports (top of file, l.1-73);
  - `run_milestone` (l.95-97) and `resume_milestone` (l.162-168): the keyword `replans` (H1);
  - two new tests right after `test_a_resume_reuses_the_interrupted_runs_merged_base` (ends l.673): T1, T2;
  - a new constant `REPLAN_WRITES` and helper `held_in_a_replan` right before `a_board_held_in` (l.858), the
    docstring and one branch of `a_board_held_in` (H2);
  - T3 at the end of the file, right after
    `test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released`.

Facts read from the code that the steps rely on:

- `w.milestone_runs(supervisors, replans)` (`wired.py` l.323-328) takes `replans: ReplanService | None | Literal["wired"] = "wired"`.
- `report["completed"]` of a milestone run where `a3` joins `A` after `a1` is `[a1, a2, a3]` in this order
  (`test_milestone_engine_service.py`, `test_a_card_added_to_a_running_story_is_run_by_the_same_run`).
- `branch(w, title)` is `subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))`, i.e.
  `m3/task-<slugify(title)>-<short id>`; for the title `a1 renamed` the slug is `a1-renamed`.
- `git(...)` answers raw stdout (not stripped): an empty `git branch --list` answers `""`, a count answers `"1\n"`.
- `Held.before` calls `when(*args)` with the positional arguments of the held call: `reclaim(token, keys)`,
  `write_lock(repo_dir)`, `comment_add(card_id, body, ...)`.
- `ReplanService.replan` makes the claim swap `records.reclaim` and then, in the next `waited` call,
  `board.write_lock(root)`; `_tell` posts the refusal comment through the poster, whose outbox flushes through
  `board.comment_add` under `board.write_lock`. The comment outbox also takes `board.write_lock` for every flush,
  which is why `the preparation` waits for the swap first.
- `w.app.ports.runs.records` and `w.app.ports.runs.board` are the very objects every service built by
  `w.milestone_runs()` holds, so `monkeypatch.setattr` on them reaches the run (as `signaling_a_comment_on` does).

---

### Task 1: whole-run tests of a rename, a merged base and a cancellation during a replan's write

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`
- Test: `tests/modules/runs/application/services/test_milestone_run_service.py`

**Interfaces:**
- Consumes: `Wired.milestone_runs(supervisors, replans)`; `retitled(w, title, new)` and `CardSeed` of `wired.py`;
  `joined(w, *seeds)`, `Held`, `playing`, `a_board`, `a_story`, `two_stories_and_their_dependent`, `branch`, `base`,
  `launched`, `phases`, `suites`, `lease_rows`, `run_rows` of `milestone_program.py`; `ReplanService`.
- Produces: `run_milestone(w, supervisors=None, *, replans="wired", **overrides)` and
  `resume_milestone(w, supervisors=None, *, run=None, replans="wired", **overrides)` (story S6 uses `replans`);
  `REPLAN_WRITES: tuple[str, str, str]`; `held_in_a_replan(w, where, monkeypatch) -> Held`; `a_board_held_in` takes
  the three new places.

- [ ] **Step 1: Add the imports (H3)**

In `tests/modules/runs/application/services/test_milestone_run_service.py`:

Replace

```python
from typing import Any
```

with

```python
from typing import Any, Literal
```

In the import block from `tests.modules.runs.application.services.milestone_program`, add `joined,` between
`integrated,` and `launched,`:

```python
    integrated,
    joined,
    launched,
```

Replace

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, Wired, git, wired
```

with

```python
from tests.modules.runs.application.wired import TASK_PHASES, TEMPLATE, CardSeed, Wired, git, retitled, wired
```

After

```python
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
```

add

```python
from unlit.modules.runs.application.services.replan_service import ReplanService
```

- [ ] **Step 2: Give `run_milestone` and `resume_milestone` the keyword `replans` (H1)**

Replace

```python
def run_milestone(w: Wired, supervisors: SuperviseFactory | None = None, **overrides: Any) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`."""
    return w.milestone_runs(supervisors).run(**{**run_of_m(w), **overrides})
```

with

```python
def run_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, replans: ReplanService | None | Literal["wired"] = "wired",
    **overrides: Any,
) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`, planned again by `replans`: the replan
    `bootstrap/` builds for `"wired"`, the default; the given replan; or, for `None`, no replan, so the run plans
    once."""
    return w.milestone_runs(supervisors, replans).run(**{**run_of_m(w), **overrides})
```

Replace

```python
def resume_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, run: str | None = None, **overrides: Any,
) -> dict[str, Any]:
    """The report of the resume of the run `run`, the run of `M` at `NOW` when none is given, with the suite `true` and
    `overrides`."""
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w) if run is None else run, **overrides}
    return w.milestone_runs(supervisors).run(None, **given)
```

with

```python
def resume_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, run: str | None = None,
    replans: ReplanService | None | Literal["wired"] = "wired", **overrides: Any,
) -> dict[str, Any]:
    """The report of the resume of the run `run`, the run of `M` at `NOW` when none is given, with the suite `true` and
    `overrides`, planned again by `replans`: the replan `bootstrap/` builds for `"wired"`, the default; the given
    replan; or, for `None`, no replan, so the run plans once."""
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w) if run is None else run, **overrides}
    return w.milestone_runs(supervisors, replans).run(None, **given)
```

- [ ] **Step 3: Run the file to prove H1 changed no default (T4)**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, the same count as before the change.

- [ ] **Step 4: Write T1 and T2**

Right after `test_a_resume_reuses_the_interrupted_runs_merged_base` (two blank lines before and after each test):

```python
def test_a_card_renamed_while_it_is_built_keeps_its_branch_for_the_next_card_after_a_replan():
    w = a_board(a_story("A", "a1", "a2"))

    def renamed_then_joined() -> None:
        retitled(w, "a1", "a1 renamed")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("a1", "implement"): renamed_then_joined})

    report = run_milestone(w)

    assert (report["done"], report["completed"], launched(w), phases(w).count(("a1", "implement"))) == (
        True, [w.ids[title] for title in ("a1", "a2", "a3")], ["a1", "a2", "a3"], 1,
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert git(REPO, "branch", "--list", f"{PREFIX}/task-a1-renamed-*") == ""
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a1"), branch(w, "a3")) == ""


def test_a_story_on_a_merged_base_is_planned_again_without_building_its_base_twice():
    w = two_stories_and_their_dependent()
    tips: list[str] = []
    built = str(worktree_for(REPO, base(w, "C")))
    suites_at_c1: list[int] = []

    def tip_kept_then_joined() -> None:
        tips.append(git(REPO, "rev-parse", base(w, "C")))
        suites_at_c1.append(suites(w).count(built))
        joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))

    playing(w, calls={("c1", "implement"): tip_kept_then_joined})

    report = run_milestone(w)

    assert (report["done"], report["bases"]) == (True, [the_base_of_c(w)])
    assert (phases(w).count(("c1", "implement")), phases(w).count(("c2", "implement"))) == (1, 1)
    assert driven(w)[-2:] == [("c1", base(w, "C")), ("c2", branch(w, "c1"))]
    assert (git(REPO, "rev-list", "--merges", "--count", f"main..{base(w, 'C')}"), [git(REPO, "rev-parse", base(w, "C"))]) == (
        "1\n", tips,
    )
    assert suites(w).count(built) == suites_at_c1[0] > 0
```

Notes for the engineer:
- `retitled` keeps the key `a1` in `w.ids`, so `branch(w, "a1")` is the branch of the old title; `driven(w)` reads the
  base each plan row records.
- `git merge-base --is-ancestor` exits non-zero (and `git` raises `CalledProcessError`) when `branch(w, "a1")` is not
  under `branch(w, "a3")`; on success it prints nothing.
- In T2 the base's own suite runs in the base's worktree twice before `c1` starts (the build's suite and the one of the
  agent that resolves the conflict), so the test does not assert `== 1`: the effect records the count when `c1` is
  implemented and the end count must equal it (the replan builds no base suite again). Spec B8 "once" is read this way.
- In T2 the default `playing` agent resolves the conflict of `A`'s and `B`'s `IMPLEMENTATION.md` at the base
  (as `test_a_resume_reuses_the_interrupted_runs_merged_base` relies on). The launch order with one slot is
  `a1, a2, b1, c1, c2`, so `driven(w)[-2:]` is `c1`, `c2`.
- If the long assert line exceeds 140 characters after `ruff check`, split it into two asserts:
  `assert git(REPO, "rev-list", "--merges", "--count", f"main..{base(w, 'C')}") == "1\n"` and
  `assert [git(REPO, "rev-parse", base(w, "C"))] == tips`.

- [ ] **Step 5: Run T1 and T2**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "renamed_while_it_is_built or planned_again_without_building"`
Expected: PASS (2 passed). The behavior was built by earlier cards (4.13-4.17), so this tests-only card has no RED
from missing code. A FAIL is E1/E2 of the spec: if only the incidental shape differs (for example the order of
`completed`), read the code and take its answer when it is the contract the design states; otherwise stop and report
the test and its output, and edit nothing in `unlit/`.

- [ ] **Step 6: Add the three places of a replan's write to `a_board_held_in` (H2)**

Right before `def a_board_held_in(`, add:

```python
REPLAN_WRITES = ("the claim swap", "the preparation", "the refusal comment")


def held_in_a_replan(w: Wired, where: str, monkeypatch: pytest.MonkeyPatch) -> Held:
    """A `Held` on the write `where` names of the replan that `a3`, joining `A` while `a1` is implemented, causes:
    `the claim swap`, the program's `records.reclaim` once `a3` joined; `the preparation`, the program's
    `board.write_lock` call once a `records.reclaim` returned after `a3` joined; `the refusal comment`, the program's
    `board.comment_add` on `M` once `a3`, joined with no blocker, has the replan's read refused."""
    chained = () if where == "the refusal comment" else ("a1",)
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=chained))})
    records, board = w.app.ports.runs.records, w.app.ports.runs.board
    if where == "the claim swap":
        held = Held(lambda *_: "a3" in w.ids)
        monkeypatch.setattr(records, "reclaim", held.before(records.reclaim))
        return held
    if where == "the preparation":
        swapped = threading.Event()
        real = records.reclaim

        def reclaim(*args: Any, **kwargs: Any) -> Any:
            answer = real(*args, **kwargs)
            if "a3" in w.ids:
                swapped.set()
            return answer

        monkeypatch.setattr(records, "reclaim", reclaim)
        held = Held(lambda *_: swapped.is_set())
        monkeypatch.setattr(board, "write_lock", held.before(board.write_lock))
        return held
    held = Held(lambda card, *_: card == w.ids["M"] and "a3" in w.ids)
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))
    return held
```

Replace the docstring and the first lines of `a_board_held_in`:

```python
def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
    """A board of `M` whose run is held in `where`: at `git fetch origin`, or at the reading of the clock made while the
    board call `where` names is under way."""
    if where == "the re-roll":
        w = a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))
        finished(w, "a2")
    else:
        w = a_board(a_story("A", "a1"))
    if where == "the fetch":
```

with

```python
def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
    """A board of `M` whose run is held in `where`: at `git fetch origin`; at the reading of the clock made while the
    board call `where` names is under way (`the start flush`, `the re-roll`, `the run-end comment`); or, for
    `the claim swap`, `the preparation` and `the refusal comment`, in that write of the replan the join of `a3` causes
    (`held_in_a_replan`)."""
    if where == "the re-roll":
        w = a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))
        finished(w, "a2")
    else:
        w = a_board(a_story("A", "a1"))
    if where in REPLAN_WRITES:
        return w, held_in_a_replan(w, where, monkeypatch)
    if where == "the fetch":
```

The rest of `a_board_held_in` stays as it is.

- [ ] **Step 7: Write T3**

At the end of the file, after `test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released`:

```python
@pytest.mark.parametrize("where", [pytest.param(where, id=where) for where in REPLAN_WRITES])
def test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released(where, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def cancelled() -> tuple[bool, int]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        held.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled())

    assert (waiting, held.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], ["started"])
```

Notes for the engineer:
- The `when` of each place answers true only for the replan's call: the lane's mark for `a1` takes the board's write
  lock after the join and before the replan, which is why `the preparation` waits for the swap; nothing posts on `M`
  before the replan on this board, which is why `the refusal comment` needs only the join (E3: a held call never
  reached makes `held.entered.wait(HANG_GUARD)` false and the test fails on its assert, never hangs).
- No case reaches the replan's pause: the cancellation reaches the task before the read ends. The default
  `unscripted` pause would fail the test if it were reached; do not script one.

- [ ] **Step 8: Run T3 and then the whole file**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "write_of_a_replan"`
Expected: PASS (3 passed: `the claim swap`, `the preparation`, `the refusal comment`). A FAIL is E1 (stop and report,
edit nothing in `unlit/`); an assertion that fails on an incidental shape only is E2.

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every existing test unchanged plus 5 new ones.

- [ ] **Step 9: Lint, architecture and size**

Run: `uv run ruff check`
Expected: `All checks passed!` (fix import order or line length only, never a rule).

Run: `uv run xarch check --strict`
Expected: no violation.

Run: `git diff -M --numstat`
Expected: one line, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 150-200 added
lines; stop and report above 400.

- [ ] **Step 10: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): a renamed card keeps its branch, a merged base is built once, and a cancel waits for a replan's write"
```

---

## Self-review against the spec

- B1-B4 (T1): Step 4, first test: `done`, `completed` `[a1, a2, a3]` (order confirmed in
  `test_milestone_engine_service.py`), `launched`, `phases` count, `driven` bases, empty `task-a1-renamed-*` list.
- B5-B8 (T2): Step 4, second test: `bases`, the two launch counts, `driven(w)[-2:]`, the merge count `"1\n"`, the tip
  equal to the one recorded during `c1`'s implementation, no new suite in the base's worktree after `c1` began.
- B9-B10 (T3): Steps 6-7, three ids, `(False, 1)` while held, then `CancelledError`, `released == [True]`, no lease
  row, `run_rows == ["started"]`.
- H1: Step 2 (both helpers, docstrings say what `replans` means); T4: Step 3 and Step 8.
- H2: Step 6 (docstring names the three places). H3: Step 1.
- E1-E3: Steps 5, 8 and the notes of Step 7.
- Out of scope respected: no other file changes; no new parameter on the existing `test_the_loop_keeps_turning...`
  or existing cancel test.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 3c7c020b -->
