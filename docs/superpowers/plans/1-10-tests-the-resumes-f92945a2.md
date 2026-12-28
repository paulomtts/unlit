# 1.10 tests: the resumes that still go on

Card `f92945a2`, parent milestone `580241cd`, plan key `live-board-2/resume-links-pass`. Plan task A6 (its last six
tests). Parent design spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch
`docs/live-board-2-spec` (cited below as "parent", by section and line). Parent plan:
`docs/superpowers/plans/2026-12-27-live-board-2.md` on the same branch.

## 1. Goal

Tests pin the resumes that the refusals of cards 1.7 (`built work: `, D11) and 1.9 (`stack: `, D12) must let through.
A run recorded before this feature still resumes. So does a run that stacks on finished cards an earlier run built
and a person has since deleted, renamed or landed. Each test also pins the git the preflight runs: none for a card
this run built, none in a fresh run beyond its one refresh, and only the ref lookups D12 names for the other cards.

This card is tests only. No file of `unlit/` changes.

## 2. Inherited constraints

- `R-LINK` (parent §2, line 100): a finished card this run did not build, whose branch is missing, is refused only
  when an unbuilt card would stack on it, or when it is the last card of a story this run has a row for. Otherwise it
  is left to Integrate.
- `R-BUILT` (parent §2, line 99): "A resume of a run recorded before this feature is not refused for the cards that
  run built around a canceled one."
- `R-SAME` (parent §2, line 107): a run whose board did not change does exactly what it does today, apart from the two
  resumes D12 names.
- D5 rule 1 (parent lines 268-273): a canceled card whose row is `done` is not kept when another `done` row of its
  story records the same base.
- D11 (parent lines 362-392, in particular 375-377 and 382): the base is compared by the card's short id, so a card
  before it that an earlier run finished and a person renamed does not refuse the plan. A built card that is canceled
  and not kept is not judged. Both resumes the reviewer found refused are planned (N4, parent lines 816-817 and 977).
- D12 (parent lines 393-431): a branch exists when `origin/<branch>` or the local branch does (lines 396-397). A
  missing branch whose next card is finished, and which does not end a story the run has a row for, is left to
  Integrate (lines 399-401). When no card before it has a branch, the card passes (lines 403-404). An earlier run's
  cards are finished work whose branches a person may have deleted, renamed or left only on `origin` (lines 418-419).
  The preflight makes a few git lookups for each finished card this run did not build, and none for a card it built
  (lines 421-424).
- Parent §8.1 (lines 655-672), row `MilestonePreflightService.preflight`: a resumed milestone run looks up in git each
  finished card the run did not build. A fresh run is not in that row: it plans as before.
- Plan task A6 (plan lines 242-262) names the six tests of this card. Plan "Global constraints" (plan lines 32-58) and
  the card's rules apply:
  - The gates `uv run pytest -q -n 4`, `uv run ruff check` and `uv run xarch check --strict` are all green with this
    card alone.
  - The card changes at most about 300 lines.
  - No `#` comments in `tests/`. Docstrings state the contract only.
  - Tests run real code wired as `bootstrap/` wires it. Only edges are faked, and `git` is real in the sandbox
    repository. Nothing is added to `tests/fakes/`.
  - No test sleeps or asserts on the wall clock.
  - No existing assertion or test is edited.
  - No edit of `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` or any
    file of `unlit/`.
- Where the card differs from the plan or the parent spec, the card is right.

## 3. What exists (built by cards 1.2 to 1.9, not changed here)

`L` = `unlit/modules/runs/application/logic`, `S` = `unlit/modules/runs/application/services` (the plan's short names).

- `MilestonePreflightService._plan` (`unlit/modules/runs/application/services/milestone_preflight_service.py:200-226`).
  For a resumed run with no story id, it works in this order: `recorded_work`, `built_tree`, `flatten_milestone(planned,
  recorded.branches)`, `assert_card_shape`, the outside-blocker check, `built_work_problems`, then
  `StoryCensusService.unlinked(root, links_to_check(plan, recorded), ...)`.
- `recorded_work` (`unlit/modules/runs/application/logic/recorded_work.py`): `kept` leaves out a `done` row whose base
  another `done` row of the same story records.
- `built_tree` (`L/built_tree.py`): a kept card that is canceled reads `done`. A card that is canceled and not kept
  stays canceled, so `flatten_milestone` drops it.
- `built_work_problems` (`L/built_work.py`), rule 5: a built card that is not first passes when its row's
  `base_branch` ends with the short id of the card before it in the plan.
- `links_to_check` (`L/stack_links.py:5`): one link per finished subtask that is not a key of `recorded.branches`.
  `needed` is True when the next subtask is not finished, or when the subtask is last and its story is in
  `recorded.stories`.
- `StoryCensusService.unlinked` (`S/story_census_service.py:90-150`). For each link, in census order, it first runs
  `rev-parse --verify --quiet refs/remotes/origin/<branch>` and then the same for `refs/heads/<branch>`.
  - When the card has no branch, the link passes unless it is `needed`.
  - When the card has a branch, the same two lookups run for each card of `before`, nearest first, until one has a ref.
  - When no card before has a ref, the link passes with no `merge-base`.
- A card the run did not build has the branch derived from its current title and id. A card the run built has its
  row's branch.
- Test helpers already in `tests/modules/runs/application/services/test_milestone_preflight_service.py`: `a_board`,
  `story`, `marked`, `with_rows`, `story_row`, `subtask_row`, `branch_of`, `renamed`, `a_tip` (from `wired.py`),
  `probes`, `census_of`, `wave_ids`, `accepted` (default `resumed`, `ran=()`), `refreshed`, `card_claim`, `CardSeed`
  and `MILESTONE_TITLE`. `accepted` asserts that the preflight ran exactly the `git` argv `ran` (by `GIT_TRACE2`), read
  the clock as stated and left the trail (store, board, refs, agents, commands) unchanged.

## 4. Behaviour the tests pin

Each case is a resume of `RESUME_RUN_ID` (a milestone run with no story id), except case 4. In every case the preflight
answers a `MilestonePreflight`, raises nothing and leaves the trail unchanged.

1. **A deleted branch before a finished card.** `Story 1` has three chained subtasks. `s1` and `s2` are `done` on the
   board, `s3` is `todo`. The run has no rows: an earlier run finished `s1` and `s2`. The branch of `s1` was deleted
   (it does not exist), and the branch of `s2` exists (a commit cut from `main`).
   - The preflight runs exactly `probes(b1)`, then `probes(b2)`, then `probes(b1)`. `s1` is missing but not needed,
     because `s2` is finished. `s2` exists, and no card before it has a branch, so it passes with no `merge-base`.
   - The census holds `s1` as `("done", None)`. `s3` is planned on `b2`, and its claim is in `keys`.
2. **A landed story with no branches is left to Integrate**, for a story `done` and for a story `merged`. `Story 1` has
   that status, and its two subtasks are `done`. `Story 2` has one `todo` subtask. The run has a row for `Story 2`
   only, with no subtask rows. No branch of `Story 1` exists.
   - The preflight runs exactly `probes(b1)` and then `probes(b2)`. `s1` is not needed (`s2` is finished). `s2` is last,
     and its story is not in the run's rows. So both pass.
   - `pre.plan.stories[0].status` is the given status, the levels are `[[Story 2]]` and `pre.tips[0]` is
     `{"story": Story 1, "tip": b2}`.
3. **No git when every finished card was built by this run.** `Story 1` has three chained subtasks: `s1` and `s2` are
   `done`, with `done` rows (`s1` on `main`, `s2` on `b1`), and `s3` is `todo`. `Story 2` is `done`, and its one
   subtask has a `done` row on `main` under a `done` story row.
   - The preflight runs no `git` at all (`accepted(w, ran=())`).
   - `s3` is planned on `b2`.
4. **A fresh run asks no such git.** The board of case 3, with no run recorded, preflighted fresh. Its finished cards
   have no branch, and a resume would look each one up.
   - The only `git` is the one refresh (`refreshed(w)`: `REFRESH`, one clock read).
   - `s3` is planned on `branch_of(s2)`.
5. **A run recorded with a card built around a canceled one resumes** (N4, `R-BUILT`). `Story 1` has the chain `a1`,
   `a2`, `a3`, `a4`. `a3` is blocked by both `a1` and `a2`, so that the chain is still one after `a2` leaves. `a1` to
   `a3` are `done`. The rows record `a1` on `main`, and `a2` and `a3` both on `b1`. Then `a2` is set `canceled` on the
   board.
   - `a2` is not kept (D5 rule 1), so it drops out of the census. D11 judges `a3` against `a1` and finds its base
     ending in `a1`'s short id. Every finished card was built by this run, so no `git` runs.
   - The census subtasks are `[a1, a3, a4]`, and the bases are `{a1: "main", a3: b1, a4: b3}`.
6. **A built card after a card an earlier run finished and a person renamed resumes** (N4, D11). `Story 1` has three
   chained subtasks: `s1` and `s2` are `done`, `s3` is `todo`. An earlier run built `s1` on its old-name branch
   `renamed(w, s1)`, which exists. The run's row records `s2` `done`, built on that old-name branch.
   - D11 passes, because the old-name base ends with `s1`'s short id.
   - The only `git` is `probes(branch_of(s1))`. Under its current name the branch of `s1` does not exist, and it is not
     needed because `s2` is finished.
   - `s3` is planned on `b2`, and its claim is in `keys`.

## 5. Out of scope

- Any change to `unlit/`. If a test of section 6 fails, that is a defect of cards 1.2 to 1.9. The engineer stops and
  reports the test and what it shows, and does not edit `unlit/` (the card's stop condition).
- The refusals themselves and their texts: cards 1.7 (D11) and 1.9 (D12), with their tests already in the file.
- Unit tests of `links_to_check` and `unlinked` (card 1.8) and of `built_tree` and `recorded_work` (cards 1.2 to 1.5).
- A resumed story run, the replan of a running milestone (`ReplanService`), and the board change made in the middle of
  a run: later cards of the milestone.
- A branch left only on `origin`. The sandbox `REPO` has no `origin`, and the `refs/remotes/origin/...` lookups are
  pinned through `probes`.

## 6. Tests

All six tests go in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, appended after
`test_the_stack_refusal_comes_before_the_claim_check` (the last test, line 1317). No new helper and no new file.

Tier: application service. The tests run over the real board, the real store and real `git` in the sandbox repository
`REPO`, wired by `wired` with only edges faked, in the shape of the 1.7 and 1.9 tests. Why this tier: what is pinned is
the wired preflight's answer. That is the plan, the bases and the keys, the exact `git` it runs, and that it writes
nothing, for whole board and row shapes. The rules under it are already unit-tested.

The code below was run against this worktree before the spec was written. All seven cases (six tests, one of them
parametrized twice) pass. `uv run ruff check` and `uv run xarch check --strict` are clean with it. It is 83 added lines
and 0 removed (`git diff -M --numstat`). So no stop condition is met, and the plan should use it as written.

```python


def test_a_deleted_branch_before_a_finished_card_does_not_refuse():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w)
    s1, s3 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 3"]
    b1 = branch_of(w, "Story 1 subtask 1")
    b2 = a_tip(branch_of(w, "Story 1 subtask 2"))

    pre = accepted(w, ran=[*probes(b1), *probes(b2), *probes(b1)])

    assert (census_of(pre)[s1], pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (("done", None), b2, True)


@pytest.mark.parametrize("status", ["done", "merged"])
def test_a_landed_story_with_no_branches_is_left_to_integrate(status):
    w = a_board(story(1, subtasks=2, status=status), story(2))
    with_rows(w, story_row(w, "Story 2"))
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")

    pre = accepted(w, ran=[*probes(b1), *probes(b2)])

    assert (pre.plan.stories[0].status, wave_ids(pre.levels), pre.tips[0]) == (
        status, [[w.ids["Story 2"]]], {"story": w.ids["Story 1"], "tip": b2},
    )


def test_no_git_is_asked_when_every_finished_card_was_built_by_this_run():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1)),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main"), status="done"),
    )

    pre = accepted(w, ran=())

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == b2


def test_a_fresh_run_asks_no_such_git():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")

    pre = refreshed(w)

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == branch_of(w, "Story 1 subtask 2")


def test_a_run_recorded_with_a_card_built_around_a_canceled_one_resumes():
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="done"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 1", "Story 1 subtask 2"], status="done"),
        CardSeed("Story 1 subtask 4", parent="Story 1", blocked_by=["Story 1 subtask 3"]),
    ])
    s1, s3, s4 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 3, 4))
    b1, b3 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 3")
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
        subtask_row(w, "Story 1 subtask 3", b1),
    ))
    marked(w, "Story 1 subtask 2", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == ([s1, s3, s4], {s1: "main", s3: b1, s4: b3})


def test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    old1 = a_tip(renamed(w, "Story 1 subtask 1"))
    b2 = branch_of(w, "Story 1 subtask 2")
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 2", old1)))
    s3 = w.ids["Story 1 subtask 3"]

    pre = accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (b2, True)
```

Notes for the planner:

- Case 1 builds its own board instead of `a_second_card_done_by_hand()`, because that helper already records a row for
  `s1`. A second `with_rows` would keep that row, and `s1` would not be looked up.
- Case 5 needs `a3` blocked by `a1` as well as `a2`. With `a3` blocked by `a2` alone, `assert_card_shape` refuses the
  board once `a2` is canceled ("can run at the same time"). That is right: a person who cancels `a2` chains `a3` to
  `a1`. `unlit update` cannot add an edge, so the edge is seeded.
- Each test is one task-sized behaviour with no production change. The plan can be one task: write the six tests, run
  them (`timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k
  '<names>'`), run `uv run ruff check`, commit. The verify step runs the full gate.

---

# 1.10 tests: the resumes that still go on — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Six application-service tests (seven cases) pin the resumes that the `built work: ` (D11) and `stack: ` (D12) refusals must let through, and the exact `git` the preflight runs for each.

**Architecture:** Tests only. All six tests are appended to the end of `tests/modules/runs/application/services/test_milestone_preflight_service.py`, after `test_the_stack_refusal_comes_before_the_claim_check` (currently the last test, ending at line 1324). They use only helpers already in that file and in `tests/modules/runs/application/wired.py`. No file of `unlit/` changes.

**Tech Stack:** Python, pytest (`pytest-xdist`), real `git` in the sandbox repository `REPO`, `uv`.

**Spec:** `docs/superpowers/specs/1-10-tests-the-resumes-f92945a2.md` (prepended in full above).

## Global Constraints

- The gates `uv run pytest -q -n 4`, `uv run ruff check` and `uv run xarch check --strict` are all green with this card alone.
- The card changes at most about 300 lines (this plan adds 83 lines, 0 removed).
- No `#` comments in `tests/`. Docstrings state the contract only.
- Tests run real code wired as `bootstrap/` wires it. Only edges are faked, and `git` is real in the sandbox repository. Nothing is added to `tests/fakes/`.
- No test sleeps or asserts on the wall clock.
- No existing assertion or test is edited.
- No edit of `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` or any file of `unlit/`.
- Stop condition: if any of the six tests fails, that is a defect of cards 1.2 to 1.9. Stop, report the test and what it shows, and do NOT edit `unlit/` or any existing test.
- STEP LIMIT: never run the whole suite or whole folders; run only the named tests. The verify step runs the full gate.
- Never use `pkill`/`killall`/pattern kills; bound commands with `timeout`.

## Review Focus

Each line names an input the spec implies and the test (in Task 1) that pins it. No line needs a test beyond the six: the spec's code was run against this worktree and every case is already covered by one of them; anything further (a branch only on `origin`, a resumed story run, a mid-run board change) is out of scope by spec §5 and owned by later cards.

1. A person deleted the branch of a card an earlier run finished, and a finished card follows it: the resume goes on, the missing card is not `needed` and no `merge-base` runs → `test_a_deleted_branch_before_a_finished_card_does_not_refuse`.
2. A whole story landed (`done` or `merged`) and its branches were cleaned up: the resume leaves it to Integrate, and its tip is still reported → `test_a_landed_story_with_no_branches_is_left_to_integrate[done|merged]`.
3. A run that built every finished card itself asks no `git` at all (R-SAME: nothing new is paid by an unchanged run) → `test_no_git_is_asked_when_every_finished_card_was_built_by_this_run`; a fresh run asks only its one refresh → `test_a_fresh_run_asks_no_such_git`.
4. A run recorded before this feature, with a card built around one a person later canceled (R-BUILT, N4): it still resumes → `test_a_run_recorded_with_a_card_built_around_a_canceled_one_resumes`.
5. A card an earlier run finished was renamed, and this run built on its old-name branch: D11 compares by short id and the resume goes on → `test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes`.

---

## File Structure

- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py` — append six tests at the end of the file (after line 1324). Nothing else in the file changes.

Helpers used (all already defined; do not add or change any):
- In the test file: `a_board(*stories)` (l.108), `story(n, *, subtasks, status, first_status, ...)` (l.84), `branch_of(w, title) -> str` (l.128), `accepted(w, act=resumed, *, ran=(), reads=0) -> MilestonePreflight` (l.220; asserts the exact `git` argv list `ran`, the clock reads and an unchanged trail), `refreshed(w) -> MilestonePreflight` (l.232), `subtask_row(w, title, base, *, status="done", branch=None)` (l.857), `story_row(w, title, *subtasks, status="started", level=0)` (l.864), `with_rows(w, *stories, **config) -> Run` (l.869), `renamed(w, title) -> str` (l.882), `census_of(pre) -> dict[str, tuple[str, str | None]]` (l.887), `probes(branch) -> list[list[str]]` (l.912), `wave_ids(levels)` (l.80).
- Imported already: `pytest`, `MILESTONE_TITLE` (from `board_seeds`), `CardSeed`, `a_tip`, `marked` (from `wired`), `card_claim` (from `claim_keys`).

---

### Task 1: The six resume tests

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (append after line 1324)

**Interfaces:**
- Consumes: the helpers listed under File Structure, unchanged.
- Produces: six test functions (no helpers): `test_a_deleted_branch_before_a_finished_card_does_not_refuse`, `test_a_landed_story_with_no_branches_is_left_to_integrate`, `test_no_git_is_asked_when_every_finished_card_was_built_by_this_run`, `test_a_fresh_run_asks_no_such_git`, `test_a_run_recorded_with_a_card_built_around_a_canceled_one_resumes`, `test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes`.

Note on TDD: this card adds tests for behaviour cards 1.2 to 1.9 already built, so there is no RED phase in production code. The RED check here is that the tests are collected and run (they did not exist before). If one fails, follow the stop condition: report, do not change `unlit/`.

- [ ] **Step 1: Confirm the tests do not exist yet**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k 'deleted_branch_before or landed_story_with_no_branches or every_finished_card_was_built or fresh_run_asks_no_such or built_around_a_canceled or person_renamed_resumes'`
Expected: `no tests ran` / all deselected (exit code 5).

- [ ] **Step 2: Append the six tests**

Append exactly this to the end of `tests/modules/runs/application/services/test_milestone_preflight_service.py` (the file's last line is `    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 2"], b2)`; the block starts with two blank lines so there are exactly two blank lines between the tests):

```python


def test_a_deleted_branch_before_a_finished_card_does_not_refuse():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w)
    s1, s3 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 3"]
    b1 = branch_of(w, "Story 1 subtask 1")
    b2 = a_tip(branch_of(w, "Story 1 subtask 2"))

    pre = accepted(w, ran=[*probes(b1), *probes(b2), *probes(b1)])

    assert (census_of(pre)[s1], pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (("done", None), b2, True)


@pytest.mark.parametrize("status", ["done", "merged"])
def test_a_landed_story_with_no_branches_is_left_to_integrate(status):
    w = a_board(story(1, subtasks=2, status=status), story(2))
    with_rows(w, story_row(w, "Story 2"))
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")

    pre = accepted(w, ran=[*probes(b1), *probes(b2)])

    assert (pre.plan.stories[0].status, wave_ids(pre.levels), pre.tips[0]) == (
        status, [[w.ids["Story 2"]]], {"story": w.ids["Story 1"], "tip": b2},
    )


def test_no_git_is_asked_when_every_finished_card_was_built_by_this_run():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1)),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main"), status="done"),
    )

    pre = accepted(w, ran=())

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == b2


def test_a_fresh_run_asks_no_such_git():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")

    pre = refreshed(w)

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == branch_of(w, "Story 1 subtask 2")


def test_a_run_recorded_with_a_card_built_around_a_canceled_one_resumes():
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="done"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 1", "Story 1 subtask 2"], status="done"),
        CardSeed("Story 1 subtask 4", parent="Story 1", blocked_by=["Story 1 subtask 3"]),
    ])
    s1, s3, s4 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 3, 4))
    b1, b3 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 3")
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
        subtask_row(w, "Story 1 subtask 3", b1),
    ))
    marked(w, "Story 1 subtask 2", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == ([s1, s3, s4], {s1: "main", s3: b1, s4: b3})


def test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    old1 = a_tip(renamed(w, "Story 1 subtask 1"))
    b2 = branch_of(w, "Story 1 subtask 2")
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 2", old1)))
    s3 = w.ids["Story 1 subtask 3"]

    pre = accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (b2, True)
```

Why each test is shaped this way (do not change the code for these reasons):
- The deleted-branch test builds its own board instead of `a_second_card_done_by_hand()`, because that helper already records a row for `s1`; with that row `s1` would not be looked up.
- In the canceled-card test, `Story 1 subtask 3` is blocked by both subtask 1 and subtask 2 so the chain stays one after subtask 2 is canceled; with subtask 3 blocked by subtask 2 alone, `assert_card_shape` rightly refuses the board ("can run at the same time").
- `accepted(w)` with no `ran` asserts that no `git` runs at all.

- [ ] **Step 3: Run the six tests**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k 'deleted_branch_before or landed_story_with_no_branches or every_finished_card_was_built or fresh_run_asks_no_such or built_around_a_canceled or person_renamed_resumes'`
Expected: `7 passed` (six tests, one parametrized twice). If any fails: STOP, report the test name and the assertion diff, and do not edit `unlit/` or existing tests.

- [ ] **Step 4: Lint and architecture checks**

Run: `uv run ruff check tests/modules/runs/application/services/test_milestone_preflight_service.py && uv run xarch check --strict`
Expected: `All checks passed!` from ruff and a clean `xarch` report.

- [ ] **Step 5: Check the size**

Run: `git diff -M --numstat`
Expected: `83	0	tests/modules/runs/application/services/test_milestone_preflight_service.py` and no other file.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "test(runs): the resumes the built-work and stack refusals let through"
```

---

## Self-Review

- Spec coverage: §4 cases 1–6 → the six tests of Task 1 (case 2 parametrized `done`/`merged`). §6 placement (append after the last test, no new helper or file) → Step 2. §5 stop condition → Global Constraints and Step 3. Gates → Steps 3–4; full gate in the verify step.
- Placeholders: none; the full code is in Step 2.
- Names: every helper used exists with the signature listed under File Structure (checked against the file at lines 80–912 and its imports).
- Review Focus: five lines, each mapped to its test in Task 1.

<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ffc98022 -->
