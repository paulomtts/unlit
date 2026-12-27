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
