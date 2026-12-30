# 3.2 runs: the preflight judges an untouched story as the start judged it

Card `c82df6d2` (plan card 9.2, `Plan-Key: live-board-3/preflight-accepted`). Requirements `R-KNOWN`, `R-LINK`,
`R-REOPEN`, `R-SAME`. Blocked by card 3.1 (`62fcefcc`), which is in place:
`unlit/modules/runs/application/logic/accepted_board.py` holds `judged_stories` and `closed_again`.

## Sources

All design and plan documents are on the branch `docs/live-board-3-spec`.

- Design `docs/superpowers/specs/2026-12-28-live-board-3-design.md`:
  - requirement table, lines 218 (`R-REOPEN`), 220 (`R-LINK`), 228 (`R-SAME`), 229 (`R-KNOWN`);
  - section 3.1, lines 237-275: the seven steps of today's resume `_plan` and the promise (lines 273-275) that none
    of them, nor their texts, change for a call without `accepted`;
  - decision D14, lines 432-481: what "touched" and "gained" mean (439-441, 447-451), how a touched and an untouched
    story are judged (442-446), what is always judged (452-453), and that a resume in this process, `unlit resume`
    and a fresh run pass no `accepted` (472-475);
  - section 6.2, lines 519-525: the service change and the new field `MilestonePreflight.warnings`.
- Plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, "Card 9.2" and "Rules for every card".
- The card text. Where it differs from the plan or the design, the card is right. The card fixes the order of the
  warnings (lookup texts first, then `before_finished` texts, each group in census order) and the test names.

## Goal

The resume preflight of a milestone run (no story id) takes an optional `accepted`: the milestone's tree as the run's
first, fresh preflight read it. With it, a story that no edit touched since then is judged as the fresh run judged
it: its stack faults become warnings on the answer, not a refusal, and a story that was `done` at the start stays
closed unless it gained an open card. A touched story is still judged in full, and this run's own work is always
judged in full. Without `accepted` nothing changes.

Nobody passes `accepted` yet. The callers come in cards 4.3 and 4.9; what is done with the warnings is card 4.11.

## Inherited constraints

- Nothing stored changes shape: no new field of a stored model, table, column, migration, event kind, run status,
  command, option or exit code (`R-SAME`, design line 228). `MilestonePreflight` is an in-memory value; its new
  field is not stored.
- For a call without `accepted`, the rules, the order, the git commands and the texts of today stay exactly as they
  are (design lines 273-275; card "Must not change"). Every existing test of the preflight stays green, unedited.
  If one fails: stop and report.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. Update the docstrings of
  `MilestonePreflight` and `MilestonePreflightService.preflight`.
- Tests run real code wired as `bootstrap/` wires it, real `git` in the sandbox repository; nothing is added to
  `tests/fakes/`; no sleep, no wall clock; temporary files only through `tmp_path`/`tempfile` (the sandbox).
- `xarch` guards: no new untested public name, no pass-through method, no four equal statements in two places, no
  `_name` imported from another module, no service that builds another service.
- Files that must not be edited: `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, and in
  `unlit/modules/runs/application/`: `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`,
  `accepted_board.py`, `left_out.py`, `left_out_service.py`, `integration_service.py`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`.
- About 250 changed lines; at 300 (`git diff -M --numstat`) stop and say where to split (the natural split: the
  domain field and service code with tests 1-4 and 10-11, then tests 5-9).

## Files

- `unlit/modules/runs/domain/preflight.py`: `MilestonePreflight` gains a field.
- `unlit/modules/runs/application/services/milestone_preflight_service.py`: `preflight` gains `accepted`; `_plan`
  changes for a resumed milestone run given `accepted`.
- `tests/modules/runs/domain/test_preflight.py`: one new test of the new field.
- `tests/modules/runs/application/services/test_milestone_preflight_service.py`: eleven new tests.

No new file.

## Behavior

### `MilestonePreflight.warnings`

`MilestonePreflight` gains `warnings: tuple[str, ...] = ()` as its **last** field, after `run_record`. Its docstring
says: `warnings` holds what the preflight let pass but warns of, in order, each text starting with
`on the board since the run started: `; it is `()` unless the preflight was given the tree of the run's start. The
value stays frozen and equal by value; two preflights that differ only in `warnings` are not equal.

### `MilestonePreflightService.preflight(..., accepted: CardNode | None = None)`

A new keyword argument, the last one of the signature.

**Who reads it.** `accepted` is read only for a resumed run (`resume_run_id` given) whose recorded run has no story id.
A fresh run and a resumed story run never read it: any value, even a tree that would raise if flattened, changes
nothing in their answer, their git commands, their clock reads or their refusals, and their `warnings` is `()`.

**Without it** (`accepted is None`), the preflight answers, refuses, runs git and reads the clock exactly as today,
and `warnings` is `()`. `unlit resume`, a fresh run and a story run pass none.

**With it, for a resumed milestone run**, `_plan` does in this order (`tree` is the milestone as the board gives it
now, `recorded` is `recorded_work(resumed, tree)`):

1. `judged = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded)`. A cycle in either tree
   raises `CensusOrderError` here, as `flatten_milestone` of the planned tree would a line later.
2. The planned tree is `closed_again(built_tree(tree, recorded), tree, accepted, judged.gained)`: a story that is
   `done` on the board now, was `done` in `accepted`, and did not gain an open card reads `done` and is not planned;
   every other story is planned as a resume plans it today (a `done` story with an open subtask reads
   `in_progress` and is planned with its open subtasks).
3. That tree is flattened with the recorded branches, levelled, and checked for shape and outside blockers as today.
4. `built_work_problems` is judged as today, over every story: its refusal `built work: ...` wins and runs no git.
5. **Touched stories.** The links that `links_to_check` gives over the census of the stories in `judged.touched` go
   to `StoryCensusService.unlinked` in one call. Texts from it refuse with `CardShapeError("stack: " + "; ".join(...))`.
   When it answers none, `before_finished` over the same touched stories refuses the same way. This is today's
   rule, restricted to the touched stories (lookup first; `before_finished` only when every lookup passed).
6. **Untouched stories.** Only when step 5 passed: the links `links_to_check` gives over the census of the other
   stories go to `unlinked` in a second call. Its texts, in census order, then the texts of `before_finished` over
   those other stories, in census order, are the answer's `warnings`, each with `on the board since the run started: `
   before it. Both groups are always collected (no short-circuit). They never refuse.
7. Tips, claim keys and the claims check (`ClaimedError`) as today.

A census of "the stories in a set" is the planned census with only those stories, in their census order; each story
keeps its subtasks, statuses, recorded branches and `blocked_by` as the planned census holds them.

**Git order.** The touched lookup runs before the untouched one. A call with no links asks no git. When step 5
refuses, the untouched lookup does not run. A `WorkflowStepError` of either lookup propagates with nothing written.

**Always judged, touched or not** (D14, lines 452-453): the shape check, the outside blockers, `built_work_problems`,
the kept cards and recorded branches (through `built_tree` and `planned_branches`), the claims. Missed marks and
reopening the board are the engine's, after the preflight, and are not changed.

**Docstring.** The `preflight` docstring states the argument: what `accepted` is, that only a resumed run without a
story reads it, the two changed rules (an untouched story's stack faults are warnings; a story `done` now and in
`accepted` that gained no open card stays closed), that `CensusOrderError` covers a cycle in `accepted` too, and that a
call without it judges every story in full and answers no warnings.

## Error paths

| Condition | Result |
| --- | --- |
| `accepted` with a cycle, resumed milestone run | `CensusOrderError`, nothing written, no git |
| `accepted` with a cycle, fresh run or story resume | not read, no error |
| built work moved, touched or not | `CardShapeError("built work: ...")`, no git (today's text) |
| a touched story's needed link is missing or does not hold the card before | `CardShapeError("stack: ...")` |
| a touched story has an open card before a finished one | `CardShapeError("stack: ...")` after its lookups passed |
| an untouched story has either fault | a warning, the plan answered |
| a lookup `git` fails | `WorkflowStepError` propagates, nothing written |
| another live run claims a key | `ClaimedError`, after all the above, as today |

## Tests

All service tests are in `tests/modules/runs/application/services/test_milestone_preflight_service.py`, the
**service tier**: they run `MilestonePreflightService` wired as `bootstrap/` wires it, over the board of `a_board`,
the store and real `git` in the sandbox repository `REPO`, because the behavior is the composition of the board read,
the run's rows, the census rules and the git lookups. They use the file's existing helpers: `a_board`, `story`,
`with_rows`, `story_row`, `subtask_row`, `cut`, `branch_of`, `added`, `marked`, `resumed`, `fresh`, `accepted` (the
helper that checks the trail, the git commands run and the clock reads), `refused`, `probes`, `missing`, `census_of`,
`wave_ids`. **The first tree** is read from the board before the edit, with
`w.app.ports.runs.board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO)` (one small helper, e.g. `start_of(w)`). The
prefix is one constant, e.g. `KNOWN = "on the board since the run started: "`, and the `before_finished` text one
helper, e.g. `stands_before(open_id, finished_id)`, giving
`card <open> is open and stands before card <finished>, which is already finished; move it after the finished cards`.
Edit no existing test or assertion.

In each case below, "Story n" and its subtasks come from `story(...)`; `s<k>` is `Story 1 subtask <k>`, `b<k>` its
branch.

1. `test_a_broken_link_of_a_story_nobody_touched_is_a_warning_with_the_tree_of_the_start`: `Story 1` with two chained
   subtasks, `s1` done by hand (`first_status="done"`), no branch for it; `Story 2` with one subtask; rows for
   `Story 2` only. First tree read; then the edit adds `Story 2 subtask 2` behind `Story 2 subtask 1`. The resume with
   `accepted` is accepted, runs exactly `probes(b1)`, plans `s2`, and `warnings == (KNOWN + missing(s1, b1),)`.
2. `test_the_same_link_refuses_once_a_card_is_added_to_its_story`: the same board and rows; the edit adds
   `Story 1 subtask 3` behind `s2`. The resume with `accepted` refuses `CardShapeError` with
   `"stack: " + missing(s1, b1)`, running `probes(b1)`.
3. `test_a_new_card_behind_a_missing_branch_is_refused_though_the_fault_is_old`: `Story 1` with one subtask done by
   hand and no branch, a row for `Story 1` (so the last link is needed, a fault already at the start). First tree
   read; the edit adds `Story 1 subtask 2` behind `s1`. Refused with `"stack: " + missing(s1, b1)`, `probes(b1)` run.
4. `test_an_open_card_before_a_finished_one_from_the_start_is_a_warning`: `Story 1` with two chained subtasks, `s1`
   todo, `s2` marked done by hand, no branch for it, no story row (the link is not needed). First tree read; no
   edit. Accepted, `probes(b2)` run, `warnings == (KNOWN + stands_before(s1, s2),)`.
5. `test_a_done_story_with_an_open_card_from_the_start_stays_closed`: `Story 1` `done` with two subtasks, `s2` marked
   todo, `b1` cut from `main`; `Story 2` open, with a row. First tree read; no edit to `Story 1`. Accepted,
   `probes(b1)` run; `Story 1` reads `done` in the census, is in no level, and `warnings == ()`.
6. `test_a_story_that_was_open_at_the_start_and_is_done_now_with_an_open_card_is_planned`: `Story 1` open, `s1` done
   with `b1` cut from `main`, `s2` todo; a row for `Story 1`. First tree read; the edit marks `Story 1` `done`.
   Accepted; `Story 1` is planned (in a level, `s2` pending) as a resume plans it today.
7. `test_a_done_story_that_gained_a_card_is_opened_and_its_old_open_card_is_planned_too`: `Story 1` `done`, `s2` marked
   todo before the first tree, `b1` cut. First tree read; the edit adds `Story 1 subtask 3` behind `s2`. Accepted,
   `probes(b1)` run; `Story 1` is planned with both `s2` and `s3` open in its level.
8. `test_built_work_that_moved_is_refused_whatever_the_start_held`: the existing `an_open_card_before_a_built_one()`
   world, the first tree read after it was set up (so the start already held the fault). Refused with
   `named(OPEN_BEFORE_BUILT, w.ids)`, no git run.
9. `test_a_built_card_set_back_to_todo_opens_its_done_story_again`: `Story 1` `done` with one subtask, the run's rows
   record `s1` `done` and the story row `done`. First tree read; the edit marks `s1` todo. Accepted, no git;
   `Story 1` is planned, `census_of(pre)[s1] == ("todo", b1)`.
10. `test_without_the_tree_of_the_start_every_story_is_judged_in_full`: the worlds of tests 1 and 5, resumed without
    `accepted`. World 1 refuses with `"stack: " + missing(s1, b1)`; world 5 plans `Story 1` again (in a level, `s2`
    open). This pins that the default keeps today's resume.
11. `test_a_fresh_run_and_a_story_resume_read_no_such_tree`: given as `accepted` a tree whose stories form a cycle (read
    from a second world, `a_sibling_cycle()`), a fresh preflight answers as `refreshed` checks it (one refresh, one
    clock read) and a resume of a story run (recorded with a `story_id`, as the existing story-resume tests record it)
    is accepted; both answer `warnings == ()`. A cycle read would have raised `CensusOrderError`, so this proves the
    tree is not read.

In `tests/modules/runs/domain/test_preflight.py`, the **domain tier** (a pure frozen value, no wiring needed):

12. A new test beside `test_a_preflight_is_frozen_and_equal_by_value`, e.g.
    `test_a_preflight_answers_no_warnings_unless_given`: `a_preflight().warnings == ()`, and
    `dataclasses.replace(a_preflight(), warnings=("w",))` keeps `("w",)` and is not equal to `a_preflight()`. The
    existing test is not edited.

Commands a step may run: `uv run pytest -q tests/modules/runs/domain/test_preflight.py
tests/modules/runs/application/services/test_milestone_preflight_service.py`, `uv run ruff check`,
`uv run xarch check --strict`. Never the whole suite inside a step.

## Review focus (for the planner)

The inputs the spec implies and no named test pins, most likely to bite first; the plan adds a test for each to the
owning task:

1. A touched story's refusal must win before the untouched lookup runs: a touched story after an untouched one in
   census order, both with a missing needed branch, refuses naming only the touched card and runs only its probes.
2. Two untouched stories, each with a lookup fault and an open-before-finished fault: warnings are both lookup texts in
   census order, then both `before_finished` texts in census order.
3. A card moved from one story to another touches both (D14 line 458): the moved-from story's old fault refuses.
4. `accepted` holding a story the board no longer holds (canceled since): no error, the story is in neither set.
5. A cycle in `accepted` on a resumed milestone run raises `CensusOrderError` with nothing written and no git.

## Out of scope

- Who passes `accepted` (cards 4.3 and 4.9) and what is done with `warnings` (card 4.11: `board_fault_known`, the
  report).
- `judged_stories` and `closed_again` themselves (card 3.1, done).
- The engine's `_board_caught_up`, `missed_marks`, `reopened_stories`, `LeftOutService`, the README.
- Any change to a call without `accepted`, any stored field, event, status, command, option or exit code.
