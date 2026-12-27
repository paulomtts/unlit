# 1.6 runs: a resumed milestone plans from what the run built — design spec

Card `a721f61d-1198-4ab7-b98c-9a32f817afd6`, plan key `live-board-2/resume-plan`, plan task A4 (without its
`built_work_problems` part). About 240 counted lines.

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch `docs/live-board-2-spec` (read
with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md` on the
same branch, Task A4 (l.195-219) and "Global constraints" (l.32-57). Where this spec and the parent differ, the card
wins, and this spec follows the card.

## 1. Goal

When `unlit resume` (or, later, a replan) preflights a **milestone** run that already has rows, the plan is made from
what the run built, not from the board alone:

- a card the run built and a person canceled since stays a link of its story's stack (`R-KEPT`);
- a card the run built keeps the branch its row records, whatever its title is now (`R-BRANCH`);
- a card under a story the board shows `done` is planned (`R-REOPEN`, the planning half only);
- a card the run built whose `done` mark the board missed is not built again (`R-ONCE`).

A run whose board nobody edited plans exactly as today (`R-SAME`).

Inherited from the parent spec:

| Constraint | Source |
|---|---|
| The three rules (Kept, Branch, Reopened) read the board for a milestone run that has rows | D5, l.263-278 |
| One plan function for a replan and a resume: the rules sit inside `MilestonePreflightService.preflight` for a resumed milestone run | D3, l.228-240 |
| Order inside the preflight: tree read, `recorded_work(resumed)`, `built_tree(tree, recorded)` judged for shape, census `flatten_milestone(..., recorded.branches)`, then the claim check | 6.2, l.474-482 |
| `milestone_card` of the answer is the node the tree read answered, raw, for every run | 6.2, l.479-481; 8.1, l.661 |
| A fresh run and a resumed story run plan as today; the preflight writes nothing | 6.2, l.481-482 |
| Contract change listed for `MilestonePreflightService.preflight` and `MilestonePreflight` | 8.1, l.657-661 |
| `R-KEPT`, `R-BRANCH`, `R-REOPEN`, `R-ONCE`, `R-SAME` | requirement table, l.95-107 |

## 2. Behavior

All of it is in `MilestonePreflightService.preflight` (`unlit/modules/runs/application/services/milestone_preflight_service.py`).

### 2.1 A resumed milestone run (`resume_run_id` given, the run's `config.story_id` is `None`)

1. `recorded = recorded_work(resumed)` (built by card 1.1, `logic/recorded_work.py`).
2. `planned = built_tree(tree, recorded)` (built by card 1.3, `logic/built_tree.py`), where `tree` is the node the one
   `self._board.tree(...)` read answered. `built_tree` returns a copy; `tree` is not changed.
3. The census is `flatten_milestone(planned, recorded.branches)`.
4. `assert_card_shape(planned)` and `assert_no_open_outside_blockers(roots, planned, plan.stories)` judge the built
   tree.
5. `plan_levels`, `story_tips` and `milestone_claims(tree.id, ...)` read that census, as today. `planned.id == tree.id`.

What this gives a caller, observably:

- **Kept.** A subtask whose row is `done`, that is in `recorded.kept` (its row's base is recorded by no other `done`
  row of its story), and whose card is now `canceled` or `archived` is in the census as `done`, with its recorded
  branch. The next subtask of its story stacks on that branch (`PlannedStory.bases[next] == recorded branch`). The
  story's `blocked_by` and the subtasks' edges stay as the board has them, so a chain that runs through the canceled
  card still passes the shape check.
- **Branch.** Every subtask whose row is `done` carries `SubtaskPlan.branch == row.branch` in the census; the bases and
  tips derived from it use that branch, even when the card's title now derives another one.
- **Reopened.** A story whose card is `done` (not `merged`) and that has a subtask neither finished nor out of play is
  in the census as `in_progress`, so its open subtasks are in `levels`, whatever the story's row says, and whether it
  has one.
- **Once.** A subtask whose row is `done` and whose card reads `in_progress` is in the census as `done`; it is not a
  card any level will build, and the next subtask stacks on its recorded branch.

The order of the refusals stays as it is today: `CensusOrderError` from the flatten, `DependencyCycleError` from
`plan_levels`, `CardShapeError` from `assert_card_shape`, `StoryBlockedError` from
`assert_no_open_outside_blockers`, then `ClaimedError` from the claim check. A refusal still leaves no git refresh,
nothing written and the clock unread (but the claim check's one read).

### 2.2 `milestone_card` of the answer

For every run, fresh, resumed milestone or resumed story: `MilestonePreflight.milestone_card` is the node the `tree`
read answered, **as read** — not the node of the `roots` read, and not the built tree. A card kept by rule Kept
reads `canceled` in `milestone_card` and `done` in the census. `find_milestone` / `find_run_milestone` still run on
the `roots` read and keep their refusals and their place before the tree read; their node is only used for its id.
`mint_run_id`, `Run.milestone_id` and the resume's `milestone_id` stamp read `milestone_card.id`, the same id as today.
Downstream readers (`milestone_engine_service.py`) read only `.id` today; the type stays `CardNode`.

### 2.3 Unchanged

- A fresh run: `flatten_milestone(tree)` with no branches, shape and blockers judged on `tree`, git refreshed once,
  clock read once for id and record, exactly as today.
- A resumed story run: `StoryCensusService.story_plan(tree, story_card, roots, ...)` reads the raw tree; no rule of
  2.1 applies. A card whose row is `done` and that was canceled since leaves the story's stack as today.
- Every resume: no git refresh, no write, no clock read beyond the claim check's.
- The board is read once by `roots` and once by `tree`; no extra read is added.

### 2.4 Docstring of `preflight`

The docstring keeps its refusal order and adds, as contract only (no history, no milestone, no implementation):

- for a resumed run without a story, the plan, the shape check and the outside-blocker check read the board with the
  run's rows: a card whose row is `done` and that was canceled or archived since stays a link of its story's stack,
  unless another `done` row of its story records the same base; a card whose row is `done` keeps that row's branch; a
  built card the board shows `in_progress` is finished; a story the board shows `done` with a subtask neither finished
  nor out of play is planned, its open subtasks included;
- `milestone_card` is the node of the tree read, as the board gave it, for every run.

## 3. Error paths

No new error and no new refusal. The refusals of 2.1 keep their order and their texts. A board that `built_tree`
makes well shaped (a chain through a kept card) is no longer refused for its shape on a resume; a board that is
misshapen for another reason is refused as today (`test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen`
stays green, unedited).

## 4. Out of scope

- Refusing built work that moved (D11, `built_work_problems`, `R-BUILT`): card 1.7. The plan task A4 tests
  `test_an_open_card_put_before_a_built_one_refuses_the_resume`, `test_two_built_cards_swapped_refuse_the_resume`,
  `test_a_built_card_moved_to_another_milestone_refuses_the_resume` and `test_the_refusal_comes_before_the_claim_check`
  belong there, not here.
- Finished cards that are no real link, looked up in git (D12, `links_to_check`, `StoryCensusService.unlinked`):
  card 1.9. This card does not call `links_to_check`.
- Writing the reopened story's status `in_progress` on the board (D5 rule 3, second half; `reopened_stories`): card
  1.11. The preflight writes nothing.
- The replan, the plan watch, the lane changes: other stories.
- No edit of `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `tests/fakes/`,
  `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`; no new event kind, run
  status, command or exit code.

## 5. Tests

All in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, the service tier: they drive
the real `MilestonePreflightService` as `bootstrap/` wires it (`wired`, real store, real board, real `git` in the
sandbox `REPO`, fake clock), because every rule is about how the real board read and the real stored rows meet; a
logic-tier test would only repeat the unit tests of `built_tree` and `recorded_work` that cards 1.1 and 1.3 already
hold. Every resume test goes through `accepted(w)` so it also proves no git, no write and no extra clock read.

The run with rows is seeded through the real store: `record_run` of `a_run(w)`, then `record_story` of each story row
without its subtasks and `record_subtask` of each subtask row (`record_run` writes no `stories`), with `StoryRun(card_id, title, level, status, subtasks=[SubtaskRun(card_id, branch, base_branch, status)])`. Row
branches and bases are those the run would have derived (`branch_of(w, title)`; the first subtask's base is
`main`). The board is changed with `marked(w, title, status)` and `added(w, [CardSeed(...)])` from
`tests/modules/runs/application/wired.py`. No helper is added outside the test file; a small private seeding helper
inside it is fine when two tests share four equal statements (`no-duplicates`).

| Test | Board and rows | Asserts |
|---|---|---|
| `test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume` | Story 1 with three chained subtasks; rows: subtask 1 and 2 `done`; then subtask 2 marked `canceled` | accepted (shape passes with the edges as the board has them); the census lists subtask 2 as `done` with its recorded branch; `pre.levels[0][0].bases[subtask 3] == branch of subtask 2`; `edges(pre.plan)` as the board has them |
| `test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume` | Story 1 with two chained subtasks, subtask 1 `done` on the board; row of subtask 1 `done` with a branch other than the one its current title derives (the row records the branch of its old title: there is no public rename helper, and this is the same stored state) | the census gives subtask 1 the recorded branch; `bases[subtask 2]` is that branch; the story's tip in `pre.tips` follows from it |
| `test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says` | parametrized over the story's row: none, `pending`, `started`, `done`. Story 1 `done` with one `done` subtask (row `done` when the story has a row), then a subtask added under it with `added`, blocked by the done one so the story stays one chain | the story is `in_progress` in the census; the added subtask is in `levels` with base the branch of the done subtask; its card claim is in `pre.keys` |
| `test_the_milestone_card_is_the_tree_as_the_board_gave_it` | parametrized over a fresh run (`refreshed`) and a resume whose kept card was canceled | `pre.milestone_card == w.app.ports.runs.board.tree(<milestone id>, repo_dir=REPO)` read after the preflight; on the resume the kept card reads `canceled` in `milestone_card` and `done` in the census |
| `test_a_built_card_whose_done_mark_was_missed_is_not_planned_again` | Story 1 with two chained subtasks; row of subtask 1 `done`; card of subtask 1 marked `in_progress` | subtask 1 is `done` in the census; the level's next card is subtask 2, based on subtask 1's recorded branch |
| `test_a_run_whose_board_nobody_edited_plans_as_before` | two stories, rows `done` for the subtasks the board shows `done`, branches derived | `edges`, `wave_ids(levels)`, each level's `bases` and `tip`, `tips` and `keys` equal those of a fresh preflight (`refreshed`) of the same board; each done subtask's census branch equals `branch_of` |
| `test_a_resumed_story_run_reads_the_board_as_it_is` | a story run (`story_id` set) of Story 1 with two chained subtasks; row of subtask 1 `done`; card of subtask 1 then marked `canceled` | the canceled card is not in the census; subtask 2 is not based on the canceled card's branch (it roots as `story_plan` roots it today) |

Plus, unedited and green: every existing test of `test_milestone_preflight_service.py` and of
`tests/modules/runs/application/services/test_resume_service.py` and `tests/modules/runs/application/test_resume.py`, which pin `R-SAME` for a board nobody edited. If one fails,
stop and say so: the parent spec's prototype ran the whole suite with these rules and none did.

## 6. Global constraints for the planner

- Gates, green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); two files. Past 300, stop and say so.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of every method
  whose contract changes (`preflight`).
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; nothing added to `tests/fakes/`. No sleep,
  no wall-clock assertion. Temporary files only through `tmp_path` or `tempfile`.
- No existing assertion is edited; no guard, gate, profile or test is loosened.
- `xarch` guards: no public name no test reaches (`dead-code.untested`), no pass-through method, no four equal
  statements in two places (`no-duplicates`), no `_name` imported from another module, no service building a service.
  A private helper split out of `_plan` is fine.
- Imports to add: `built_tree` from `unlit.modules.runs.application.logic.built_tree`, `recorded_work` from
  `unlit.modules.runs.application.logic.recorded_work`.
