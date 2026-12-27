## Spec

# 1.9 runs: a resumed milestone refuses a finished card that is no real link

Card `0e9d1c8a`, parent milestone `580241cd`, plan key `live-board-2/resume-links`. Plan task A6 (its first six
tests). Parent design spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch
`docs/live-board-2-spec` (cited below as "parent", by section and line). Parent plan:
`docs/superpowers/plans/2026-12-27-live-board-2.md` on the same branch.

## 1. Goal

`unlit resume` of a milestone run refuses to stack on a card that is `done` (or `merged`) on the board, that this run
did not build, and whose branch is missing (when an unbuilt card would stack on it, or it ends a story the run has a
row for) or does not hold the branch of the card before it. The refusal names the card, its branch and what to do.
Today such a resume plans on the card and can end `done` without the work of the cards before it (parent D12, lines
406-412).

## 2. Inherited constraints

- `R-LINK` (parent §2, line 100): every finished card this run did not build is looked up; its branch must hold the
  branch of the nearest card before it whose branch exists; a missing branch is refused when an unbuilt card would
  stack on it, or when it is the last card of its story and the run has a row for that story; else it is left to
  Integrate. The refusal names the card, the branch and what to do.
- D12 (parent lines 393-431): the refusal is `CardShapeError("stack: ...")`. Every such card is looked up, not only the
  last one (lines 406-408, the `a3` / `a4` case). A card a person finished by hand on its own branch, cut from the card
  before it, passes (lines 424-425). The preflight makes a few git lookups for each finished card this run did not
  build and none for a card it built (lines 423-424).
- Parent §6.2 (lines 474-481): for a resumed milestone run, in this order: tree read, `recorded_work(resumed)`,
  `built_tree`, `flatten_milestone`, `built_work_problems` (D11), then the cards of `links_to_check` looked up through
  `StoryCensusService.unlinked`, any it names refusing (D12), then the claim check. A fresh run and a resumed story run
  plan as today. The preflight writes nothing.
- Parent §6.2 (lines 483-487): `unlinked` uses `ref_exists` for `refs/remotes/origin/<branch>` and
  `refs/heads/<branch>`, and `merge-base --is-ancestor` through `WorkflowSteps.run_git`.
- Plan task A6 (plan lines 242-262): the check sits in `preflight`, resumed run with no story id, after the built-work
  check and before the claim check; `"stack: " + "; ".join(...)`.
- Plan "Global constraints" (plan lines 32-58) and the card's rules: gates `uv run pytest -q -n 4`,
  `uv run ruff check`, `uv run xarch check --strict` all green with this card alone; at most about 300 changed lines;
  no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests run real code wired as
  `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no
  sleep and no wall-clock assertion; no existing assertion edited; no edit of `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `unlit/modules/runs/domain/models.py`,
  `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`,
  `board_milestone_service.py`, `board_run_service.py`; no new event kind, run status, command or exit code.
- Where the card differs from the plan or the parent spec, the card is right. The plan's other six A6 tests (the
  resumes that must still pass) belong to card 1.10.

## 3. What exists

- `links_to_check(census, recorded)` in `unlit/modules/runs/application/logic/stack_links.py:5` (card 1.8): one
  `StackLink(card, before, needed)` per finished subtask whose id is not a key of `recorded.branches`; `before` is
  every earlier subtask of its story, nearest first; `needed` is True when the next subtask is not finished, or when
  it is the last subtask and its story's id is in `recorded.stories`. Not changed.
- `StoryCensusService.unlinked(root, links, *, branch_prefix)` in
  `unlit/modules/runs/application/services/story_census_service.py:90` (card 1.8): one text per failing link, in
  order; `[]` and no git when `links` is empty. Per link it runs, in this order: `ref_exists` of
  `refs/remotes/origin/<branch>` then `refs/heads/<branch>` of the card; if neither exists, the missing-branch text
  when `needed`, else nothing more; otherwise the same two lookups for each card of `before` until one exists (none:
  pass); then `merge-base --is-ancestor <ref before> <first ref of the card>` per found ref of the card before, until
  one answers yes. Not changed. The two texts, exactly:
  - missing: `card <card id> is done, this run did not build it, and its branch <branch> does not exist; cancel the
    card to leave it out of the stack`
  - not holding: `branch <branch> of done card <card id>, which this run did not build, does not hold <before>, the
    branch of the card before it; merge <before> into <branch>, or cancel card <card id>`
- `MilestonePreflightService` (`unlit/modules/runs/application/services/milestone_preflight_service.py`) already holds
  `self._stories: StoryCensusService` (line 53). `_plan` (line 200), branch `resumed is None or story_id is None`,
  raises the `built work: ` refusal at lines 211-214 and then computes `tips` and `keys`; `preflight` calls `_plan`
  before `self._records.live_claim(...)` (line 145). `_built` (line 227) already computes `recorded_work(resumed)`.
- The git argv each lookup runs in the sandbox repository `REPO` (no `origin`):
  - `ref_exists(REPO, ref)`: `["-C", str(REPO), "rev-parse", "--verify", "--quiet", ref]`
    (`unlit/modules/workflow/application/services/repository_git_service.py:35`).
  - `run_git(REPO, ("merge-base", "--is-ancestor", a, b))`: `["-C", str(REPO), "merge-base", "--is-ancestor", a, b]`.

## 4. Behaviour

In `MilestonePreflightService.preflight`, for a resume (`resume_run_id` given) whose loaded run has
`config.story_id is None`:

1. After the `built work: ` check passes and before the claim check, the service asks
   `self._stories.unlinked(root, links_to_check(plan, recorded), branch_prefix=branch_prefix)`, where `plan` is the
   census `flatten_milestone` made, `recorded` is `recorded_work(resumed)`, and `branch_prefix` is the resumed run's.
2. When the answer is non-empty, `preflight` raises `CardShapeError("stack: " + "; ".join(problems))`, the texts in the
   order `unlinked` gives them (stories in census order, subtasks in story order).
3. With that refusal: nothing is written to the store or the board, no agent is launched, no command runs, the clock is
   not read; the only git run is the read-only lookups of step 1.
4. A `WorkflowStepError` raised by a lookup propagates unchanged, with nothing written and the clock unread.
5. A card this run built (its id is a key of `recorded.branches`) is never looked up. When every finished card was
   built by this run, no git runs.
6. A fresh run (`resume_run_id is None`) and a resumed story run (`config.story_id` set) make no such lookup; their
   branches of `_plan` are unchanged.

### Order of refusals

After every refusal `_plan` already raises (shape, outside blockers, `built work: `) and before `ClaimedError`. When a
`built work: ` problem exists, that refusal wins and no `stack:` lookup runs.

### Docstring of `preflight`

The refusal-order sentence gains, right after the `built work: ` clause and before the resumed-story-run git clause:
for a resumed milestone run, `CardShapeError` whose text is `stack: ` and the texts of `StoryCensusService.unlinked`
joined by `; `, for the links `links_to_check` gives of the finished cards this run did not build, after read-only git
(each such card's branch, and the branches before it, looked up on `origin` and locally, and ancestry checks), a
`WorkflowStepError` of a lookup propagating with nothing written; a card this run built is never looked up, and a
fresh run and a resumed story run make no such lookup. Contract only: no history, no milestone name, no
implementation detail beyond what a caller can observe. The class docstring stays valid and is not changed.

## 5. Shape of the change

- `milestone_preflight_service.py`: import `links_to_check` from
  `unlit.modules.runs.application.logic.stack_links`. Inside `if resumed is not None:` of the no-story branch of
  `_plan`, after the `built work: ` raise, compute the problems and raise as above. Reuse the `RecordedWork` that
  `_built` computes instead of calling `recorded_work` twice: change `_built` to answer `(tree, recorded | None)` and
  take `.branches` where `flatten_milestone` needs it. No new method on the service (a method that only forwards
  fails `pass-through`); the service builds no other service. About 15 lines of code and docstring.
- Tests: about 160 lines added, about 8 lines changed in one existing test (section 7). No new file.

## 6. Tests

All in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, appended at the end. Tier:
application service, over the real board, real store and real `git` in the sandbox repository `REPO`, wired by
`wired` (only edges faked). Why this tier: the behaviour is the call site inside the wired preflight: which cards it
hands to `unlinked`, its place in the order of refusals, the exact git it runs, and that nothing is written. The rule
texts and ref logic are already unit-tested in `tests/modules/runs/application/services/test_story_census_service.py`
(card 1.8); these tests prove the wiring over the board shapes D12 names.

### Test-file helpers (new, module level, with contract docstrings)

- `probes(branch: str) -> list[list[str]]`: the two `git` argv of looking `branch` up:
  `[["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}"], lookup(branch)]`.
- `holds(before: str, branch: str) -> list[str]`: the argv that asks whether local `before` is an ancestor of local
  `branch`: `["-C", str(REPO), "merge-base", "--is-ancestor", f"refs/heads/{before}", f"refs/heads/{branch}"]`.
- `cut(name: str, base: str) -> str`: the branch `name` cut in `REPO` from `base` with one empty commit `tip <name>`,
  `REPO` left on `main`; answers `name`. Uses `git(REPO, ...)`: `checkout -q -b name base`,
  `commit -q --allow-empty -m "tip <name>"`, `checkout -q main`. (Do not import `_branch` from `wired.py`:
  `private-imports`.)
- `missing_text(card_id: str, branch: str) -> str` and `not_holding_text(card_id: str, branch: str, before: str) ->
  str`: the two texts of section 3, exactly. (May be inlined in the tests if a helper would draw `dead-code` or
  duplicate the census test's own helper; the expected strings must be written out, not derived from the service.)

Branch names come from `branch_of(w, title)`; for a card added after `wired`, from
`subtask_branch(PREFIX, SubtaskPlan(<id>, <title>, "done"))`. All branches and board edits are made before the
`refused` / `accepted` call, so `trail(w)` (which includes `git for-each-ref`) is taken after them.

### The six tests

Each refusing test calls `error = refused(w, CardShapeError, resumed, ran=[...])` (asserts exactly that git, no clock
read, the trail unchanged) and asserts `str(error)` equals the whole expected message, `"stack: "` included.

1. `test_a_card_another_run_built_on_main_refuses_the_resume` (D12 line 410, a `--card` run on `main`)
   - Board: `a_board(story(1, subtasks=3, first_status="done"))`, then `marked(w, "Story 1 subtask 2", "done")`.
   - Rows: `with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))`.
   - Git: `a_tip(b1)` and `a_tip(b2)` (both cut from `main`), `b1, b2 = branch_of(w, "Story 1 subtask 1"),
     branch_of(w, "Story 1 subtask 2")`.
   - `ran = [*probes(b2), *probes(b1), holds(b1, b2)]`.
   - Expected: `"stack: " + not_holding_text(<Story 1 subtask 2 id>, b2, b1)`: names `b1` as the branch to merge and
     `b2` as the one to merge into.
2. `test_two_cards_built_elsewhere_are_both_checked` (D12 lines 406-408)
   - Board: `a_board(story(1, subtasks=5, first_status="done"))`, then `marked` subtasks 3 and 4 `done`; subtask 5
     stays `todo`.
   - Rows: `Story 1` started with subtask 1 done on base `main` and subtask 2 done on base `b1`.
   - Git: `a_tip(b1)`; `cut(b2, b1)`; `cut(b3, "main")` (`a3` built on `main`); `cut(b4, b3)` (`a4` built on `a3`).
   - Links: subtask 3 (`needed` False, subtask 4 is finished) and subtask 4 (`needed` True). Subtask 4 holds `b3` and
     passes; subtask 3 does not hold `b2` and fails.
   - `ran = [*probes(b3), *probes(b2), holds(b2, b3), *probes(b4), *probes(b3), holds(b3, b4)]`.
   - Expected: exactly `"stack: " + not_holding_text(<subtask 3 id>, b3, b2)`; `b4` is not named. This proves a card
     whose own link passes does not hide a broken card before it.
3. `test_a_card_built_under_another_prefix_refuses_the_resume_naming_the_missing_branch` (D12 line 411)
   - Board, rows: as test 1 (subtask 2 marked `done`, subtask 3 `todo`).
   - Git: `a_tip(subtask_branch("elsewhere", SubtaskPlan(<subtask 2 id>, "Story 1 subtask 2", "done")))`: the card's
     work exists, under another prefix only. No branch under `PREFIX` for subtask 2.
   - `ran = probes(b2)`.
   - Expected: `"stack: " + missing_text(<subtask 2 id>, b2)`, `b2` being the branch under `PREFIX`.
4. `test_a_card_added_and_set_done_by_hand_with_a_card_after_it_refuses_the_resume` (D12 line 412)
   - Board: `a_board(story(1, first_status="done"))`. Rows: `Story 1` started with subtask 1 done on base `main`.
   - Then `new = added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"],
     status="done"), CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"])])` (the
     `status` is set through the program's own `update`, as a person sets it). No branch for the added card.
   - `ran = probes(<branch of the added subtask 2>)`.
   - Expected: `"stack: " + missing_text(new["Story 1 subtask 2"], <its branch>)`.
5. `test_a_last_card_set_done_by_hand_refuses_the_resume`
   - Board: `a_board(story(1, subtasks=2, first_status="done"))`, then `marked(w, "Story 1 subtask 2", "done")`.
   - Rows: `Story 1` has a row (started) holding only subtask 1 done on base `main`; the story's id is in the run's
     rows, so the last card is `needed`.
   - No branch for subtask 2. `ran = probes(b2)`.
   - Expected: `"stack: " + missing_text(<subtask 2 id>, b2)`.
6. `test_a_card_finished_by_hand_on_its_branch_over_the_card_before_is_a_link` (D12 lines 424-425)
   - Board, rows: as test 1 (subtask 2 marked `done`, subtask 3 `todo`).
   - Git: `a_tip(b1)`; `cut(b2, b1)`.
   - `pre = accepted(w, ran=[*probes(b2), *probes(b1), holds(b1, b2)])` (no clock read beyond the store's own, trail
     unchanged).
   - Assert: `(census_of(pre)[<subtask 2 id>], pre.levels[0][0].bases[<subtask 3 id>],
     card_claim(<subtask 3 id>) in pre.keys) == (("done", b2), b2, True)`: the next card stacks on the hand-made
     branch.

### Kept green, not edited

Every other existing test of the file and of `tests/modules/runs` and `tests/acceptance`. In particular
`test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run` and the fresh-run tests (exact `REFRESH` git: a fresh
run makes no lookup), `test_a_resumed_story_run_reads_the_board_as_it_is` (`ran=()`: a story run makes no lookup), and
`test_a_run_whose_board_nobody_edited_plans_as_before`, the canceled, renamed and missed-mark tests (`ran=()`: a card
this run built is never looked up).

## 7. The one permitted edit of an existing test

`test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says`, case `no story row` (settled by the card's
DECISION of 2026-12-27). There `Story 1 subtask 1` is `done`, has no row and no branch, and the added `Story 1 subtask
2` (todo) would stack on it, so the new check refuses it. Change, for that case only:

- before the resume, `a_tip(branch_of(w, "Story 1 subtask 1"))` (a real branch cut from `main`);
- `accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))`: one link, no card before it, so the two ref lookups and
  nothing else.

Carry the difference in the parametrize list (for example a second parameter `linked: bool`, True only for
`no story row`; the ids stay the same), not in an `if` on `story_status`. The other three cases keep no branch and
`ran=()` (their subtask row puts the card in `recorded.branches`). The asserted tuple (status, levels, both bases,
claim) is not touched. Any other existing test that fails is a stop.

## 8. Out of scope

- The resumes that must still pass (plan A6's `test_a_deleted_branch_before_a_finished_card_does_not_refuse`,
  `test_a_landed_story_with_no_branches_is_left_to_integrate`,
  `test_no_git_is_asked_when_every_finished_card_was_built_by_this_run`, `test_a_fresh_run_asks_no_such_git`, and the
  two N4 tests): card 1.10.
- Any change to `links_to_check`, `StoryCensusService.unlinked`, their texts, `built_work_problems`, `built_tree`, the
  census, the shape or outside-blocker checks.
- The replan's use of this preflight (`ReplanService`, `PlanWatchService`), opening stories on resume (A7), notices,
  comments and README text.
- Fetching from `origin` before the lookups: refs are judged as they are.

## 9. Stop conditions

- An existing test of a resume fails, other than the case of section 7: stop and say so.
- The change passes 300 changed lines (`git diff -M --numstat`): stop and say so.

## 10. Review focus (inputs no listed test pins)

1. A card whose branch exists only on `origin` (`refs/remotes/origin/<b>`): `unlinked` reads it there; covered by the
   census service tests, not here (the sandbox has no `origin`).
2. A `stack:` problem and another run's live claim on a plan key together: `CardShapeError` must win, the clock unread
   (the order of section 4; the call site is before `live_claim`, as the `built work:` check already proves with
   `test_the_refusal_comes_before_the_claim_check`).
3. A `built work:` problem and a `stack:` problem together: only `built work:` is raised and no lookup runs.
4. A `WorkflowStepError` from a ref lookup: propagates unchanged; the preflight must not catch it (covered by
   `test_a_ref_lookup_failure_of_unlinked_propagates` at the service level).
5. Several stories each with a failing link: one `stack:` error, texts joined by `; ` in census order.

---

# 1.9 runs: a resumed milestone refuses a finished card that is no real link — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `MilestonePreflightService.preflight` of a resumed milestone run raises `CardShapeError("stack: ...")` when a finished card this run did not build is no real link of its stack, as `StoryCensusService.unlinked` judges it.

**Architecture:** One call site in `MilestonePreflightService._plan`, branch "resumed run with no story", right after the `built work: ` refusal and before `_plan` returns (so before the claim check in `preflight`). `_built` answers the `RecordedWork` it already computes, so `recorded_work` runs once; `links_to_check(plan, recorded)` picks the cards, `self._stories.unlinked(...)` runs the read-only git. Tests are application-service tests over the real board, store and `git` in the sandbox repository.

**Tech Stack:** Python 3.13, pytest over the wired program (`tests/modules/runs/application/wired.py`), real `git`, ruff, xarch.

**Spec:** `docs/superpowers/specs/1-9-runs-a-resumed-0e9d1c8a.md` (copied in full above, section "Spec").

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); this card is about 15 lines of code and about 170 of tests.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code wired as `bootstrap/` wires it, only edges faked; `git` real in the sandbox repository `REPO`; nothing added to `tests/fakes/`.
- No sleep and no wall-clock assertion; no existing assertion edited (the one permitted change is spec section 7, and it leaves the asserted tuple untouched).
- Do not edit `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`.
- Do not change `links_to_check`, `StoryCensusService.unlinked`, their texts, `built_work_problems`, `built_tree`, the census, the shape or outside-blocker checks.
- No new event kind, run status, command or exit code; no new method on `MilestonePreflightService` (a forwarding method fails `pass-through`); the service builds no other service.
- Do not import `_branch` from `wired.py` (`private-imports`).
- Line length 140 (`ruff.toml`); keep docstring lines near 120 like their neighbours.
- Never run the whole suite or whole folders while implementing; run the one test file (`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py`). The verify step runs the gate.
- Stop and say so if an existing test of a resume fails other than the case of spec section 7, or if the change passes 300 changed lines.

## Review Focus

1. A `built work:` problem and a `stack:` problem together: only `built work:` is raised and no lookup runs — the code raises `built work:` first; pinned by the existing `test_an_open_card_put_before_a_built_one_refuses_the_resume` (its board has a done card `Story 1 subtask 1` recorded, so no link; and `refused(..., ran=())`) plus the new `test_a_built_work_refusal_wins_and_asks_no_git` (Task 1), whose board also holds an unbuilt done card with no branch.
2. A `stack:` problem and another run's live claim on a plan key together: `CardShapeError` wins with the clock unread — pinned by the new `test_the_stack_refusal_comes_before_the_claim_check` (Task 1).
3. Several stories each with a failing link: one `stack:` error, texts joined by `; ` in census order — pinned by the new `test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order` (Task 1).
4. A card this run built is never looked up and a resumed story run makes no lookup — pinned by the unchanged existing tests that run `accepted(w)` with `ran=()` (`test_a_run_whose_board_nobody_edited_plans_as_before`, the canceled, renamed and missed-mark tests, `test_a_resumed_story_run_reads_the_board_as_it_is`); a fresh run by every `refreshed` test (exact `REFRESH` git).
5. A card whose branch exists only on `origin`, and a `WorkflowStepError` from a ref lookup: the sandbox has no `origin` and a failing lookup cannot be staged through the wired preflight without faking git; both are pinned at the service level in `tests/modules/runs/application/services/test_story_census_service.py` (card 1.8), and the preflight catches nothing around the call. No extra test here.

## Deviations from the spec, and why

- Spec test 6 asserts `census_of(pre)[<subtask 2 id>] == ("done", b2)`. `flatten_milestone` gives a subtask that is not a key of `recorded.branches` the branch `None` (its docstring: "every other subtask carries `None`"), so that value would be `("done", None)` and the assertion would fail for a reason that has nothing to do with this card. The test asserts the status alone, `"done"`, and keeps the base of subtask 3 (`b2`, derived through `subtask_branch`) and the claim, which carry the spec's point: the next card stacks on the hand-made branch.
- Spec test 2 marks subtasks 3 and 4 `done`; it also says subtask 2 is "done on base `b1`". A row `done` with the board showing `todo` reads `todo` (`built_tree` only turns `in_progress` into `done`; `test_a_built_card_a_person_put_back_to_todo_is_planned_again_on_its_recorded_branch`), so subtask 2 is marked `done` on the board too, as the spec's story requires. The links and the git are as the spec lists them.
- The two text helpers are named `missing` and `unheld`, not `missing_text` and `not_holding_text`, so they are not taken for the census test's helpers of those names (different signatures). Their strings are written out, not derived from the service.
- Section 7's difference is carried by a parameter `linked: tuple[str, ...]` (the titles whose branch is cut before the resume) and a comprehension, with no `if` in the test.
- Three tests are added beyond the spec's six, one per Review Focus item 1-3 (about 45 lines); the change stays well under 300 lines.

---

### Task 1: the `stack:` refusal of a resumed milestone run

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (imports at lines 1-30; `preflight` docstring lines 91-94; `_plan` lines 205-214; `_built` lines 227-231)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (new helpers after `a_dropped_built_card`, which ends at line 909; the parametrized test at lines 948-974; new tests appended at the end, after line 1167)

**Interfaces:**
- Consumes (exist already, unchanged):
  - `links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]` in `unlit/modules/runs/application/logic/stack_links.py`.
  - `StoryCensusService.unlinked(self, root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]` in `unlit/modules/runs/application/services/story_census_service.py` — per link, `rev-parse --verify --quiet refs/remotes/origin/<b>` then `refs/heads/<b>` for the card; when neither exists, the missing text if `needed`, else nothing; else the same two lookups per card of `before` until one exists (none: pass); then `merge-base --is-ancestor <ref before> <first ref of card>`.
  - `recorded_work(run: Run) -> RecordedWork` (`branches: Mapping[str, str]`, `kept`, `stories`); `RecordedWork` in `unlit/modules/runs/domain/census.py`.
  - Test file helpers that exist: `a_board`, `story`, `with_rows`, `story_row`, `subtask_row`, `branch_of`, `lookup`, `accepted`, `refused`, `resumed`, `held`, `census_of`, `named`, `OPEN_BEFORE_BUILT`, `an_open_card_before_a_built_one`, `STORE_READS`, `PREFIX`; from `wired.py`: `a_tip(name) -> str` (branch cut from `main` with one commit), `added(w, seeds) -> dict[str, str]`, `marked(w, title, status)`, `git(repository, *args) -> str`, `CardSeed`; `subtask_branch`, `SubtaskPlan`, `card_claim`, `CardShapeError` already imported.
- Produces: no new public name. `preflight`'s contract gains the `stack: ` refusal. Card 1.10 adds the resumes that must still pass, using the test helpers `probes`, `holds`, `cut`, `missing`, `unheld` defined here.

- [ ] **Step 1: Add the test helpers**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, right after the function `a_dropped_built_card` (it ends with `    return w` at line 909) and before `@pytest.mark.parametrize("status", ["canceled", "archived"])`, insert:

```python


def probes(branch: str) -> list[list[str]]:
    """The arguments of the two `git` that look the branch `branch` up, on `origin` and then locally."""
    return [["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}"], lookup(branch)]


def holds(before: str, branch: str) -> list[str]:
    """The arguments of the `git` that asks whether the local branch `before` is an ancestor of the local branch `branch`."""
    return ["-C", str(REPO), "merge-base", "--is-ancestor", f"refs/heads/{before}", f"refs/heads/{branch}"]


def cut(name: str, base: str) -> str:
    """The branch `name`, cut in `REPO` from `base` with one empty commit `tip <name>`, `REPO` left on `main`."""
    git(REPO, "checkout", "-q", "-b", name, base)
    git(REPO, "commit", "-q", "--allow-empty", "-m", f"tip {name}")
    git(REPO, "checkout", "-q", "main")
    return name


def missing(card_id: str, branch: str) -> str:
    """The refusal text of the done card `card_id`, which the run did not build, whose branch `branch` does not exist."""
    return (
        f"card {card_id} is done, this run did not build it, and its branch {branch} does not exist; "
        "cancel the card to leave it out of the stack"
    )


def unheld(card_id: str, branch: str, before: str) -> str:
    """The refusal text of the done card `card_id`, which the run did not build, whose branch `branch` does not hold
    `before`, the branch of the card before it."""
    return (
        f"branch {branch} of done card {card_id}, which this run did not build, does not hold {before}, "
        f"the branch of the card before it; merge {before} into {branch}, or cancel card {card_id}"
    )


def a_second_card_done_by_hand(subtasks: int = 3) -> Wired:
    """`Story 1` with `subtasks` chained subtasks, the first two `done`, the rest `todo`; a run whose rows record only
    the first `done`, on the branch it derives, stacked on `main`."""
    w = a_board(story(1, subtasks=subtasks, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    return w
```

(`a_second_card_done_by_hand` is the board of spec tests 1, 3, 5 and 6; `marked` comes before `with_rows`, as in the spec, so the run's rows exist before `trail` is taken in each test.)

- [ ] **Step 2: Change the one permitted existing test (spec section 7)**

Replace the parametrize list and the body of `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says` (lines 948-974). The old text:

```python
@pytest.mark.parametrize("story_status", [
    pytest.param(None, id="no story row"),
    pytest.param("pending", id="a pending story row"),
    pytest.param("started", id="a started story row"),
    pytest.param("done", id="a done story row"),
])
def test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says(story_status):
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    rows = [] if story_status is None else [
        story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status=story_status),
    ]
    with_rows(w, *rows)
    new = added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])["Story 1 subtask 2"]
    tip = subtask_branch(PREFIX, SubtaskPlan(new, "Story 1 subtask 2", "todo"))

    pre = accepted(w)
```

The new text (everything from `assert (` on stays exactly as it is):

```python
@pytest.mark.parametrize("story_status, linked", [
    pytest.param(None, ("Story 1 subtask 1",), id="no story row"),
    pytest.param("pending", (), id="a pending story row"),
    pytest.param("started", (), id="a started story row"),
    pytest.param("done", (), id="a done story row"),
])
def test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says(story_status, linked):
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    rows = [] if story_status is None else [
        story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status=story_status),
    ]
    with_rows(w, *rows)
    new = added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])["Story 1 subtask 2"]
    tip = subtask_branch(PREFIX, SubtaskPlan(new, "Story 1 subtask 2", "todo"))
    ran = [argv for title in linked for argv in probes(a_tip(branch_of(w, title)))]

    pre = accepted(w, ran=ran)
```

Why: in `no story row`, `Story 1 subtask 1` is `done`, has no row (so this run did not build it) and the added `Story 1 subtask 2` (todo) would stack on it, so the link is `needed`. With its branch cut from `main` it exists and has no card before it: the two ref lookups and nothing else. The other three cases record the card in a `done` row, so no link and no git.

- [ ] **Step 3: Append the failing tests**

Append at the end of the file (after `test_the_refusal_comes_before_the_claim_check`):

```python


def test_a_card_another_run_built_on_main_refuses_the_resume():
    w = a_second_card_done_by_hand()
    b1, b2 = a_tip(branch_of(w, "Story 1 subtask 1")), a_tip(branch_of(w, "Story 1 subtask 2"))

    error = refused(w, CardShapeError, resumed, ran=[*probes(b2), *probes(b1), holds(b1, b2)])

    assert str(error) == "stack: " + unheld(w.ids["Story 1 subtask 2"], b2, b1)


def test_two_cards_built_elsewhere_are_both_checked():
    w = a_board(story(1, subtasks=5, first_status="done"))
    for k in (2, 3, 4):
        marked(w, f"Story 1 subtask {k}", "done")
    b1, b2, b3, b4 = (branch_of(w, f"Story 1 subtask {k}") for k in (1, 2, 3, 4))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
    ))
    a_tip(b1)
    cut(b2, b1)
    cut(b3, "main")
    cut(b4, b3)

    error = refused(w, CardShapeError, resumed, ran=[
        *probes(b3), *probes(b2), holds(b2, b3), *probes(b4), *probes(b3), holds(b3, b4),
    ])

    assert str(error) == "stack: " + unheld(w.ids["Story 1 subtask 3"], b3, b2)


def test_a_card_built_under_another_prefix_refuses_the_resume_naming_the_missing_branch():
    w = a_second_card_done_by_hand()
    s2 = w.ids["Story 1 subtask 2"]
    b2 = branch_of(w, "Story 1 subtask 2")
    a_tip(subtask_branch("elsewhere", SubtaskPlan(s2, "Story 1 subtask 2", "done")))

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(s2, b2)


def test_a_card_added_and_set_done_by_hand_with_a_card_after_it_refuses_the_resume():
    w = a_board(story(1, first_status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    new = added(w, [
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="done"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"]),
    ])["Story 1 subtask 2"]
    branch = subtask_branch(PREFIX, SubtaskPlan(new, "Story 1 subtask 2", "done"))

    error = refused(w, CardShapeError, resumed, ran=probes(branch))

    assert str(error) == "stack: " + missing(new, branch)


def test_a_last_card_set_done_by_hand_refuses_the_resume():
    w = a_second_card_done_by_hand(subtasks=2)
    b2 = branch_of(w, "Story 1 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 2"], b2)


def test_a_card_finished_by_hand_on_its_branch_over_the_card_before_is_a_link():
    w = a_second_card_done_by_hand()
    s2, s3 = w.ids["Story 1 subtask 2"], w.ids["Story 1 subtask 3"]
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    b2 = cut(branch_of(w, "Story 1 subtask 2"), b1)

    pre = accepted(w, ran=[*probes(b2), *probes(b1), holds(b1, b2)])

    assert (census_of(pre)[s2][0], pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == ("done", b2, True)


def test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order():
    w = a_board(
        story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
    )
    marked(w, "Story 1 subtask 2", "done")
    marked(w, "Story 2 subtask 2", "done")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main"), level=1),
    )
    first, second = branch_of(w, "Story 1 subtask 2"), branch_of(w, "Story 2 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=[*probes(first), *probes(second)])

    assert str(error) == (
        "stack: " + missing(w.ids["Story 1 subtask 2"], first) + "; " + missing(w.ids["Story 2 subtask 2"], second)
    )


def test_a_built_work_refusal_wins_and_asks_no_git():
    w = an_open_card_before_a_built_one()
    added(w, [CardSeed("Story 2", parent=MILESTONE_TITLE), CardSeed("Story 2 subtask 1", parent="Story 2", status="done")])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_the_stack_refusal_comes_before_the_claim_check():
    w = a_second_card_done_by_hand()
    held(w, card_claim(w.ids["Story 1 subtask 3"]))
    b2 = branch_of(w, "Story 1 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 2"], b2)
```

Notes on the three extra tests, so the engineer can check them by hand:

- `test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order`: in each story, subtask 1 is built by
  this run (a `done` row) and subtask 2 is `done` on the board, unbuilt, the last of its story, and its story has a row,
  so its link is `needed`; it has no branch, so each link runs only its own two probes and fails with the missing text.
  `Story 2` is blocked by `Story 1`, so the census puts `Story 1` first whatever the sibling order; the two texts come
  in that order, joined by `; `, after one `stack: `.
- `test_a_built_work_refusal_wins_and_asks_no_git`: `an_open_card_before_a_built_one()` raises `built work:`. The added
  `Story 2 subtask 1` is `done` and this run did not build it, so it is a link; `unlinked` looks a link's branch up
  (two probes) before it reads `needed`, so had the `stack:` check run first the trace would hold those probes. The
  test asserts `ran=()` and the `built work:` text: `built work:` wins and no lookup runs.
- `test_the_stack_refusal_comes_before_the_claim_check`: another run's live claim on the plan key of `Story 1 subtask 3`; `refused(..., reads=0)` proves `CardShapeError` wins and the clock is not read (a `ClaimedError` reads it).

- [ ] **Step 4: Run the file to verify the new tests fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py`

Expected: FAIL. The refusing tests (`test_a_card_another_run_built_on_main_refuses_the_resume`, `test_two_cards_built_elsewhere_are_both_checked`, `test_a_card_built_under_another_prefix_refuses_the_resume_naming_the_missing_branch`, `test_a_card_added_and_set_done_by_hand_with_a_card_after_it_refuses_the_resume`, `test_a_last_card_set_done_by_hand_refuses_the_resume`, `test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order`, `test_the_stack_refusal_comes_before_the_claim_check`) fail with `Failed: DID NOT RAISE <class 'unlit.modules.runs.domain.errors.CardShapeError'>` (the last one may instead raise `ClaimedError`, which `pytest.raises(CardShapeError)` lets through as an error). `test_a_card_finished_by_hand_on_its_branch_over_the_card_before_is_a_link` and `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says[no story row]` fail on the traced git (`[] != [[...rev-parse...], ...]`). `test_a_built_work_refusal_wins_and_asks_no_git` already passes (it pins the order and must keep passing). Every other test passes.

- [ ] **Step 5: Import `links_to_check` and `RecordedWork` in the service**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`, after the line

```python
from unlit.modules.runs.application.logic.run_id import mint_run_id
```

add

```python
from unlit.modules.runs.application.logic.stack_links import links_to_check
```

and change

```python
from unlit.modules.runs.domain.census import Census
```

to

```python
from unlit.modules.runs.domain.census import Census, RecordedWork
```

(`ruff check` sorts imports with isort rules: `stack_links` sorts after `run_id` and before `story_tips`, which is where the line goes.)

- [ ] **Step 6: Make `_built` answer the recorded work**

Replace

```python
def _built(tree: CardNode, resumed: Run | None) -> tuple[CardNode, Mapping[str, str] | None]:
    if resumed is None:
        return tree, None
    recorded = recorded_work(resumed)
    return built_tree(tree, recorded), recorded.branches
```

with

```python
def _built(tree: CardNode, resumed: Run | None) -> tuple[CardNode, RecordedWork | None]:
    if resumed is None:
        return tree, None
    recorded = recorded_work(resumed)
    return built_tree(tree, recorded), recorded
```

(`Mapping` stays imported: `preflight` still uses it for `harness_timeouts` and `task_edits`.)

- [ ] **Step 7: Raise the `stack:` refusal in `_plan`**

Replace

```python
        if resumed is None or story_id is None:
            planned, branches = _built(tree, resumed)
            plan = flatten_milestone(planned, branches)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            if resumed is not None:
                problems = built_work_problems(plan, resumed, _outside(roots, tree))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
```

with

```python
        if resumed is None or story_id is None:
            planned, recorded = _built(tree, resumed)
            plan = flatten_milestone(planned, None if recorded is None else recorded.branches)
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            if resumed is not None and recorded is not None:
                problems = built_work_problems(plan, resumed, _outside(roots, tree))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
                unlinked = self._stories.unlinked(root, links_to_check(plan, recorded), branch_prefix=branch_prefix)
                if unlinked:
                    raise CardShapeError("stack: " + "; ".join(unlinked))
```

(`resumed is not None` and `recorded is not None` are the same condition, since `_built` answers `None` exactly for a fresh run; both are named so a type checker narrows both.)

- [ ] **Step 8: Extend the `preflight` docstring**

In the docstring of `preflight`, replace these lines

```
        blocker reopened since; for a resumed milestone run, `CardShapeError` whose text is `built work: ` and the texts
        of `built_work_problems` joined by `; `, given the ids of the board's cards outside the milestone, when a card it
        built has moved, a fresh run and a resumed story run making no such check; for a resumed story run, the
        read-only git of `StoryCensusService.story_plan` (each done
```

with

```
        blocker reopened since; for a resumed milestone run, `CardShapeError` whose text is `built work: ` and the texts
        of `built_work_problems` joined by `; `, given the ids of the board's cards outside the milestone, when a card it
        built has moved, a fresh run and a resumed story run making no such check; for a resumed milestone run,
        `CardShapeError` whose text is `stack: ` and the texts of `StoryCensusService.unlinked` joined by `; `, for the
        links `links_to_check` gives of the finished cards this run did not build, after read-only git (each such
        card's branch, and the branches before it, looked up on `origin` and locally, and ancestry checks), a
        `WorkflowStepError` of a lookup propagating with nothing written, a card this run built never being looked up
        and a fresh run and a resumed story run making no such lookup; for a resumed story run, the
        read-only git of `StoryCensusService.story_plan` (each done
```

The class docstring is not changed.

- [ ] **Step 9: Run the file to verify everything passes**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py`

Expected: PASS, every test. If any existing test of a resume fails (other than the `no story row` case already changed in Step 2), stop and say so: that is spec section 9's stop condition.

- [ ] **Step 10: Run the neighbouring tests of the call site and the linters**

Run, each on its own:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_story_census_service.py tests/cli/commands/test_resume.py
uv run ruff check unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
uv run xarch check --strict
git diff -M --numstat
```

Expected: tests PASS; ruff `All checks passed!`; xarch with no finding; the numstat sum of added plus deleted under about 300 (expected about 200). A failing resume test in `tests/cli/commands/test_resume.py` is a stop (spec section 9). An xarch `dead-code` or `no-duplicates` finding on a test helper: inline the helper's string into its tests rather than loosening anything.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): a resumed milestone run refuses a finished card that is no real link"
```

The commit message must end with the `Plan-Hash` trailer of this plan when the harness asks for it on card branches.

---

## Self-review

- Spec §4.1-2 (call site, order of texts, `"stack: " + "; ".join`): Task 1 Step 7; texts in census order pinned by `test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order` and, within a story, `test_two_cards_built_elsewhere_are_both_checked`.
- §4.3 (nothing written, no agent, no command, clock unread, only the lookups): every refusing test uses `refused(..., ran=[...])`, which compares the trail, the exact git and `reads=0`.
- §4.4 (`WorkflowStepError` propagates): no `try` around the call; pinned at the service level (Review Focus 5).
- §4.5 (built card never looked up; all built → no git): Step 7 hands only `links_to_check` links; existing `ran=()` resumes pin it.
- §4.6 (fresh run, resumed story run unchanged): the branch condition `resumed is not None and recorded is not None` is false for a fresh run; the story branch is untouched; pinned by `refreshed` tests and `test_a_resumed_story_run_reads_the_board_as_it_is`.
- Order of refusals: after `built work:` (`test_a_built_work_refusal_wins_and_asks_no_git`) and before `ClaimedError` (`test_the_stack_refusal_comes_before_the_claim_check`).
- Docstring: Step 8, contract only.
- Shape of the change (§5): `_built` answers `(tree, recorded | None)`; no new method; one import. Step 5-7.
- Tests (§6): all six, with the two deviations listed above; helpers `probes`, `holds`, `cut` as specified; text helpers renamed `missing` / `unheld`.
- §7: Step 2, carried by the parameter `linked`, asserted tuple untouched.
- §9 stop conditions: Global Constraints and Steps 9-10.
- Placeholders: none. Names used across steps: `probes`, `holds`, `cut`, `missing`, `unheld`, `a_second_card_done_by_hand`, `links_to_check`, `RecordedWork`, `_built` — consistent.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text c2e071cb -->
