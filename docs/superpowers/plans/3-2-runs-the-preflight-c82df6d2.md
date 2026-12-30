# 3.2 runs: the preflight judges an untouched story as the start judged it — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `MilestonePreflightService.preflight` takes an optional `accepted` (the milestone tree of the run's first,
fresh preflight); on a resumed milestone run it turns an untouched story's stack faults into
`MilestonePreflight.warnings` and keeps a story closed that was `done` at the start and gained no open card.

**Architecture:** `MilestonePreflight` gains a last field `warnings: tuple[str, ...] = ()`. In
`milestone_preflight_service.py`, `_plan` computes `judged_stories(...)` from the two trees and the run's rows,
plans from `closed_again(built_tree(...), ...)`, and moves the stack check into a new private method
`_stack_warnings` that refuses for the touched stories and returns warnings for the others. With `accepted is None`
the method runs today's exact call (`unlinked(...) or before_finished(plan)`) over the whole census and returns `()`.

**Tech Stack:** Python 3.13, dataclasses, pydantic `CardNode`, pytest (service tier over real `git` in the sandbox
repository), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/3-2-runs-the-preflight-c82df6d2.md` (copied in full below, section "The card").

## Global Constraints

- Nothing stored changes shape: no new field of a stored model, table, column, migration, event kind, run status,
  command, option or exit code (`R-SAME`). `MilestonePreflight` is in-memory; its new field is not stored.
- For a call without `accepted`, the rules, the order, the git commands and the texts of today stay exactly as they
  are. Every existing test of the preflight stays green, unedited. If one fails: stop and report.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# type: ignore[misc]` stay); docstrings state the
  contract only. Update the docstrings of `MilestonePreflight` and `MilestonePreflightService.preflight`.
- Tests run real code wired as `bootstrap/` wires it, real `git` in the sandbox repository; nothing is added to
  `tests/fakes/`; no sleep, no wall clock; temporary files only through `tmp_path`/`tempfile` (the sandbox).
- `xarch` guards: no new untested public name, no pass-through method, no four equal statements in two places, no
  `_name` imported from another module, no service that builds another service.
- Do not edit: `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, and in `unlit/modules/runs/application/`: `recorded_work.py`, `built_tree.py`,
  `built_work.py`, `stack_links.py`, `accepted_board.py`, `left_out.py`, `left_out_service.py`,
  `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`,
  `board_run_service.py`.
- About 250 changed lines; at 300 (`git diff -M --numstat` against the branch start) stop and say where to split
  (the natural split: Tasks 1-2, then Task 3).
- Line length is 140 (`ruff.toml`). Two blank lines between top-level definitions.
- Commands a step may run: `uv run pytest -q tests/modules/runs/domain/test_preflight.py
  tests/modules/runs/application/services/test_milestone_preflight_service.py` (or one `::test_name` of them),
  `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite inside a step. Wrap a long run in
  `timeout 600`.

## Review Focus

1. A touched story after an untouched one in census order, both with a missing needed branch: the refusal names only
   the touched card and only its probes run (the untouched lookup never starts). Pinned by
   `test_a_touched_story_refuses_before_an_untouched_one_is_looked_up` (Task 2).
2. Two untouched stories, each with a lookup fault and an open-before-finished fault: warnings are both lookup texts
   in census order, then both `before_finished` texts in census order. Pinned by
   `test_warnings_hold_every_lookup_text_then_every_before_finished_text_in_census_order` (Task 2).
3. A card moved from one story to another touches both: the moved-from story's old fault refuses. Pinned by
   `test_a_card_moved_to_another_story_touches_the_story_it_left` (Task 2).
4. `accepted` holding a story the board no longer holds (canceled since): no error, no lookup for it, no warning.
   Pinned by `test_a_story_canceled_since_the_start_is_judged_in_neither_set` (Task 2).
5. A cycle in `accepted` on a resumed milestone run raises `CensusOrderError`, nothing written, no git. Pinned by
   `test_a_cycle_in_the_tree_of_the_start_refuses_a_resumed_milestone_run_before_git` (Task 2).

## Files

- Modify: `unlit/modules/runs/domain/preflight.py` (class `MilestonePreflight`, lines 13-38): new last field and
  docstring sentence. (Task 1)
- Modify: `tests/modules/runs/domain/test_preflight.py`: one new test after
  `test_a_preflight_is_frozen_and_equal_by_value`, `replace` imported. (Task 1)
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py`: `preflight` gains `accepted`
  and passes `warnings`; `_plan` gains `accepted`, returns a fifth element; new method `_stack_warnings`; new
  module helper `_stories_in` and constant `_KNOWN`. (Tasks 2 and 3)
- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py`: imports, four helpers and
  sixteen new tests appended at the end of the file. No existing test or assertion is edited. (Tasks 2 and 3)

No new file.

---

## The card (the spec of this plan)

### 3.2 runs: the preflight judges an untouched story as the start judged it

Card `c82df6d2` (plan card 9.2, `Plan-Key: live-board-3/preflight-accepted`). Requirements `R-KNOWN`, `R-LINK`,
`R-REOPEN`, `R-SAME`. Blocked by card 3.1 (`62fcefcc`), which is in place:
`unlit/modules/runs/application/logic/accepted_board.py` holds `judged_stories` and `closed_again`.

#### Sources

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

#### Goal

The resume preflight of a milestone run (no story id) takes an optional `accepted`: the milestone's tree as the run's
first, fresh preflight read it. With it, a story that no edit touched since then is judged as the fresh run judged
it: its stack faults become warnings on the answer, not a refusal, and a story that was `done` at the start stays
closed unless it gained an open card. A touched story is still judged in full, and this run's own work is always
judged in full. Without `accepted` nothing changes.

Nobody passes `accepted` yet. The callers come in cards 4.3 and 4.9; what is done with the warnings is card 4.11.

#### Inherited constraints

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

#### Files

- `unlit/modules/runs/domain/preflight.py`: `MilestonePreflight` gains a field.
- `unlit/modules/runs/application/services/milestone_preflight_service.py`: `preflight` gains `accepted`; `_plan`
  changes for a resumed milestone run given `accepted`.
- `tests/modules/runs/domain/test_preflight.py`: one new test of the new field.
- `tests/modules/runs/application/services/test_milestone_preflight_service.py`: eleven new tests.

No new file.

#### Behavior

##### `MilestonePreflight.warnings`

`MilestonePreflight` gains `warnings: tuple[str, ...] = ()` as its **last** field, after `run_record`. Its docstring
says: `warnings` holds what the preflight let pass but warns of, in order, each text starting with
`on the board since the run started: `; it is `()` unless the preflight was given the tree of the run's start. The
value stays frozen and equal by value; two preflights that differ only in `warnings` are not equal.

##### `MilestonePreflightService.preflight(..., accepted: CardNode | None = None)`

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

#### Error paths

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

#### Tests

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

#### Review focus (for the planner)

The inputs the spec implies and no named test pins, most likely to bite first; the plan adds a test for each to the
owning task:

1. A touched story's refusal must win before the untouched lookup runs: a touched story after an untouched one in
   census order, both with a missing needed branch, refuses naming only the touched card and runs only its probes.
2. Two untouched stories, each with a lookup fault and an open-before-finished fault: warnings are both lookup texts in
   census order, then both `before_finished` texts in census order.
3. A card moved from one story to another touches both (D14 line 458): the moved-from story's old fault refuses.
4. `accepted` holding a story the board no longer holds (canceled since): no error, the story is in neither set.
5. A cycle in `accepted` on a resumed milestone run raises `CensusOrderError` with nothing written and no git.

#### Out of scope

- Who passes `accepted` (cards 4.3 and 4.9) and what is done with `warnings` (card 4.11: `board_fault_known`, the
  report).
- `judged_stories` and `closed_again` themselves (card 3.1, done).
- The engine's `_board_caught_up`, `missed_marks`, `reopened_stories`, `LeftOutService`, the README.
- Any change to a call without `accepted`, any stored field, event, status, command, option or exit code.

---

## Background the engineer needs

- `MilestonePreflightService.preflight` (`unlit/modules/runs/application/services/milestone_preflight_service.py`)
  is stage 1 of a milestone run. `_plan` builds the census (`Census`, `unlit/modules/runs/domain/census.py`), and for
  a resumed run without a story (`resumed.config.story_id is None`) it refuses with `CardShapeError("built work: ...")`
  and then `CardShapeError("stack: ...")`. Today's stack line is
  `broken = self._stories.unlinked(root, links, branch_prefix=branch_prefix) or before_finished(plan)`.
- `links_to_check(census, recorded)` and `before_finished(census)` (`logic/stack_links.py`) both work story by story,
  so running them over a census that holds only some of the stories gives exactly those stories' links and texts, in
  census order. `StoryCensusService.unlinked(root, links, ...)` runs two `git rev-parse` per link (origin, then local)
  and more only when a branch exists; with no link it runs no git.
- `judged_stories(accepted_census, now_census, recorded) -> JudgedStories(touched, gained)` and
  `closed_again(planned, tree, accepted, gained) -> CardNode` are in `logic/accepted_board.py` (card 3.1, done; do
  not edit). `flatten_milestone(tree)` raises `CensusOrderError` for a cycle among stories.
- Test helpers in `tests/modules/runs/application/services/test_milestone_preflight_service.py`:
  `a_board(*stories)` builds the board in the sandbox repository `REPO`; `story(n, subtasks=, status=,
  first_status=, blocked_by=)` gives the seeds of `Story n` and its subtasks `Story n subtask k` (chained);
  `with_rows(w, *story_rows)` records the run `RESUME_RUN_ID` with those rows (`with_rows(w)` records a run with no
  rows); `story_row`, `subtask_row`; `marked(w, title, status)` and `added(w, seeds)` (returns `{title: id}`; it does
  **not** add to `w.ids`) and `moved(w, title, parent)` edit the board; `a_tip(name)` and `cut(name, base)` make
  branches; `branch_of(w, title)` is a subtask's derived branch; `probes(branch)` is the two lookups of a branch;
  `missing(card_id, branch)` is the missing-branch text; `accepted(w, act, ran=, reads=)` runs `act`, asserts
  nothing was written, exactly the git `ran` ran and the clock was read `reads` times beside the store's one read;
  `refused(w, error, act, ran=, reads=)` asserts `act` raises `error` the same way (no store read counted);
  `refreshed(w)` is a fresh preflight with one refresh; `census_of(pre)` maps subtask id to `(status, branch)`;
  `wave_ids(pre.levels)`; `geometry(pre)`; `card_claim(id)`; `named(text, w.ids)`; `OPEN_BEFORE_BUILT` and
  `an_open_card_before_a_built_one()`; `a_chained_milestone()`; `a_sibling_cycle()`; `an_escalated_run(w,
  story_id=)`; `resumed(w, **overrides)` and `fresh(w, **overrides)`; `partial` is already imported.
- `fresh_sandbox()` (`tests/fakes/edges.py`) empties the sandbox so a second world can be built in the same test;
  build the first world, read what you need from it, call `fresh_sandbox()`, then build the second. A `CardNode`
  read from the first world stays a plain value.

---

### Task 1: `MilestonePreflight.warnings`

**Files:**
- Modify: `unlit/modules/runs/domain/preflight.py:13-38` (class `MilestonePreflight`)
- Test: `tests/modules/runs/domain/test_preflight.py` (new test after `test_a_preflight_is_frozen_and_equal_by_value`,
  line 58)

**Interfaces:**
- Consumes: nothing new.
- Produces: `MilestonePreflight.warnings: tuple[str, ...] = ()`, the last field, after `run_record`. Task 2 passes
  `warnings=warnings` to the constructor.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/domain/test_preflight.py` change line 1 from

```python
from dataclasses import FrozenInstanceError
```

to

```python
from dataclasses import FrozenInstanceError, replace
```

and insert directly after the end of `test_a_preflight_is_frozen_and_equal_by_value` (after its
`assert (preflight == a_preflight(), preflight.run_id) == (True, RUN_ID)` line), with two blank lines before and after:

```python
def test_a_preflight_answers_no_warnings_unless_given():
    warned = replace(a_preflight(), warnings=("w",))

    assert (a_preflight().warnings, warned.warnings, warned == a_preflight()) == ((), ("w",), False)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/domain/test_preflight.py::test_a_preflight_answers_no_warnings_unless_given`
Expected: FAIL with `TypeError: ... unexpected keyword argument 'warnings'` (from `replace`).

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/domain/preflight.py`, class `MilestonePreflight`, replace the docstring lines

```python
    `tips` its stories' tip branches and `keys` the claim keys the run holds. `run_record` is the run row the recorded
    stage writes, and `run_id` its id. Equal by value.
    """
```

with

```python
    `tips` its stories' tip branches and `keys` the claim keys the run holds. `run_record` is the run row the recorded
    stage writes, and `run_id` its id. `warnings` holds what the preflight let pass but warns of, in order, each text
    starting with `on the board since the run started: `; it is `()` unless the preflight was given the tree of the
    run's start. Equal by value.
    """
```

and after the field line `    run_record: Run` (the last field of `MilestonePreflight`, before `@dataclass(frozen=True)`
of `RecordedMilestoneRun`) add

```python
    warnings: tuple[str, ...] = ()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_preflight.py`
Expected: all PASS (the existing `test_a_preflight_is_frozen_and_equal_by_value` unchanged and green).

- [ ] **Step 5: Lint and guards**

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/preflight.py tests/modules/runs/domain/test_preflight.py
git commit -m "feat(runs): MilestonePreflight carries the warnings the preflight let pass"
```

---

### Task 2: the touched stories refuse, the untouched ones warn

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (imports; `preflight` signature,
  docstring, `_plan` call and return; `_plan`; new `_stack_warnings`; new `_stories_in`; new `_KNOWN`)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (imports; helpers and twelve
  tests appended at the end of the file)

**Interfaces:**
- Consumes: `MilestonePreflight(..., warnings=...)` from Task 1;
  `judged_stories(accepted: Census, now: Census, recorded: RecordedWork) -> JudgedStories` (`.touched`,
  `.gained: frozenset[str]`) from `unlit.modules.runs.application.logic.accepted_board`.
- Produces: `MilestonePreflightService.preflight(..., accepted: CardNode | None = None) -> MilestonePreflight`;
  private `_plan(..., accepted: CardNode | None)` returning
  `tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str], tuple[str, ...]]`, whose `_plan` body
  holds the lines
  ```python
              touched: frozenset[str] | None = None
              if recorded is not None and accepted is not None:
                  touched = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded).touched
  ```
  that Task 3 replaces. Test helpers `KNOWN`, `start_of(w)`, `stands_before(open_id, finished_id)`,
  `a_card_done_by_hand_beside_a_run()`, `a_done_story_with_an_open_card()` used by Task 3.

- [ ] **Step 1: Add the imports of the test file**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`:

change

```python
from tests.fakes.edges import HERE, REPO, SANDBOX
```

to

```python
from tests.fakes.edges import HERE, REPO, SANDBOX, fresh_sandbox
```

in the `from tests.modules.runs.application.wired import (...)` list, add `    moved,` on its own line directly after
`    marked,`; and after the line `from unlit.modules.runs.domain.preflight import MilestonePreflight` add

```python
from unlit.modules.runs.domain.published import CardNode
```

- [ ] **Step 2: Append the helpers and the failing tests**

Append at the very end of the same file (after
`test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes`), two blank lines before each
top-level definition:

```python
KNOWN = "on the board since the run started: "


def start_of(w: Wired) -> CardNode:
    return w.app.ports.runs.board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO)


def stands_before(open_id: str, finished_id: str) -> str:
    return (
        f"card {open_id} is open and stands before card {finished_id}, which is already finished; "
        "move it after the finished cards"
    )


def a_card_done_by_hand_beside_a_run() -> Wired:
    """`Story 1` with its first of two subtasks `done` on no branch, `Story 2`; a run whose rows hold `Story 2` alone."""
    w = a_board(story(1, subtasks=2, first_status="done"), story(2))
    with_rows(w, story_row(w, "Story 2"))
    return w


def a_done_story_with_an_open_card() -> Wired:
    """`Story 1` `done` with its second of two subtasks `todo`, `Story 2`; a run whose rows hold `Story 2` alone."""
    w = a_board(story(1, subtasks=2, status="done"), story(2))
    marked(w, "Story 1 subtask 2", "todo")
    a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w, story_row(w, "Story 2"))
    return w


def test_a_broken_link_of_a_story_nobody_touched_is_a_warning_with_the_tree_of_the_start():
    w = a_card_done_by_hand_beside_a_run()
    start = start_of(w)
    added(w, [CardSeed("Story 2 subtask 2", parent="Story 2", blocked_by=["Story 2 subtask 1"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (wave_ids(pre.levels), card_claim(w.ids["Story 1 subtask 2"]) in pre.keys, pre.warnings) == (
        [[w.ids["Story 1"], w.ids["Story 2"]]], True, (KNOWN + missing(w.ids["Story 1 subtask 1"], b1),),
    )


def test_the_same_link_refuses_once_a_card_is_added_to_its_story():
    w = a_card_done_by_hand_beside_a_run()
    start = start_of(w)
    added(w, [CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_a_new_card_behind_a_missing_branch_is_refused_though_the_fault_is_old():
    w = a_board(story(1, first_status="done"))
    with_rows(w, story_row(w, "Story 1"))
    start = start_of(w)
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_an_open_card_before_a_finished_one_from_the_start_is_a_warning():
    w = a_board(story(1, subtasks=2))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w)

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=probes(branch_of(w, "Story 1 subtask 2")))

    assert pre.warnings == (KNOWN + stands_before(w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]),)


def test_built_work_that_moved_is_refused_whatever_the_start_held():
    w = an_open_card_before_a_built_one()

    error = refused(w, CardShapeError, partial(resumed, accepted=start_of(w)))

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_without_the_tree_of_the_start_every_story_is_judged_in_full():
    broken = a_card_done_by_hand_beside_a_run()
    b1 = branch_of(broken, "Story 1 subtask 1")
    text, expected = str(refused(broken, CardShapeError, resumed, ran=probes(b1))), missing(broken.ids["Story 1 subtask 1"], b1)
    fresh_sandbox()
    w = a_done_story_with_an_open_card()

    pre = accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (text, pre.plan.stories[0].status, wave_ids(pre.levels), card_claim(w.ids["Story 1 subtask 2"]) in pre.keys) == (
        "stack: " + expected, "in_progress", [[w.ids["Story 1"], w.ids["Story 2"]]], True,
    )


def test_a_fresh_run_and_a_story_resume_read_no_such_tree():
    cycle = start_of(a_sibling_cycle())
    fresh_sandbox()
    w = a_chained_milestone()
    started = accepted(w, partial(fresh, accepted=cycle), ran=REFRESH, reads=1)
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w, partial(resumed, accepted=cycle))

    assert (started.warnings, pre.warnings, wave_ids(pre.levels)) == ((), (), [[w.ids["Story 1"]]])


def test_a_cycle_in_the_tree_of_the_start_refuses_a_resumed_milestone_run_before_git():
    cycle = start_of(a_sibling_cycle())
    fresh_sandbox()
    w = a_chained_milestone()
    an_escalated_run(w)

    assert "could not be ordered" in str(refused(w, CensusOrderError, partial(resumed, accepted=cycle)))


def test_a_touched_story_refuses_before_an_untouched_one_is_looked_up():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]))
    with_rows(w)
    start = start_of(w)
    added(w, [CardSeed("Story 2 subtask 3", parent="Story 2", blocked_by=["Story 2 subtask 2"])])
    b2 = branch_of(w, "Story 2 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 2 subtask 1"], b2)


def test_warnings_hold_every_lookup_text_then_every_before_finished_text_in_census_order():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, subtasks=3, first_status="done", blocked_by=["Story 1"]))
    marked(w, "Story 1 subtask 3", "done")
    marked(w, "Story 2 subtask 3", "done")
    with_rows(w)
    titles = {(n, k): f"Story {n} subtask {k}" for n in (1, 2) for k in (1, 2, 3)}
    card = {key: w.ids[title] for key, title in titles.items()}
    branch = {key: branch_of(w, title) for key, title in titles.items()}
    ran = [argv for key in ((1, 1), (1, 3), (2, 1), (2, 3)) for argv in probes(branch[key])]

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=ran)

    assert pre.warnings == tuple(KNOWN + text for text in (
        missing(card[1, 1], branch[1, 1]), missing(card[2, 1], branch[2, 1]),
        stands_before(card[1, 2], card[1, 3]), stands_before(card[2, 2], card[2, 3]),
    ))


def test_a_card_moved_to_another_story_touches_the_story_it_left():
    w = a_board([*story(1, subtasks=2, first_status="done"), CardSeed("Loose card", parent="Story 1")], story(2, subtasks=0))
    with_rows(w)
    start = start_of(w)
    moved(w, "Loose card", "Story 2")
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_a_story_canceled_since_the_start_is_judged_in_neither_set():
    w = a_board(story(1), story(2, first_status="done"))
    with_rows(w)
    start = start_of(w)
    marked(w, "Story 2", "canceled")

    pre = accepted(w, partial(resumed, accepted=start))

    assert ([each.id for each in pre.plan.stories], wave_ids(pre.levels), pre.warnings) == (
        [w.ids["Story 1"]], [[w.ids["Story 1"]]], (),
    )
```

Why each expectation holds (so a failure can be read):

- Test 1: `Story 1`'s subtask ids and statuses are as at the start, so it is untouched; its first subtask is done,
  not built (no subtask row), and the next is open, so its link is needed and the branch is missing: a warning, one
  lookup (`probes(b1)`). `Story 2` gained a card, is touched, and has no finished subtask: no git.
- Tests 2 and 3: the added card touches `Story 1`, so its missing needed branch refuses. In test 3 the story row
  made the last link needed already at the start.
- Test 4: the last subtask's link is not needed (no story row), so `probes(b2)` passes it; `Story 1` is untouched, so
  `before_finished`'s text is a warning.
- Test 8: `built_work_problems` judges every story; no git runs.
- Test 10: without `accepted`, world 1 refuses as today; in world 5, `Story 1` is `done` with an open subtask, so
  `built_tree` reads it `in_progress` and plans it (its first subtask's branch exists: `probes(b1)` only).
- Test 11: a cycle would raise `CensusOrderError` if read; the fresh run answers with one refresh and one clock
  read, the story resume with no git.
- Review focus tests: `Story 2` is blocked by `Story 1` so the census order is fixed. In the moved test, `Story 2`
  has no subtask at the start and only `Loose card` now, so both stories' shapes hold on the board now.

- [ ] **Step 3: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "tree_of_the_start or nobody_touched or added_to_its_story or fault_is_old or from_the_start_is_a_warning or whatever_the_start_held or no_such_tree or untouched_one_is_looked_up or before_finished_text or story_it_left or neither_set"`
Expected: FAIL for every test except `test_without_the_tree_of_the_start_every_story_is_judged_in_full` (which pins
today's behavior and PASSES now), each failure a
`TypeError: MilestonePreflightService.preflight() got an unexpected keyword argument 'accepted'`.

- [ ] **Step 4: Implement `accepted` in the service**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

(a) After the import line `from unlit.kernel.time import Clock` add

```python
from unlit.modules.runs.application.logic.accepted_board import judged_stories
```

(b) Directly before `class MilestonePreflightService:` (one blank line above, after the imports, as `ruff`'s import
sorting wants it before a constant, and two below), add

```python
_KNOWN = "on the board since the run started: "
```

(c) In the signature of `preflight`, after the line `        resumed_max_limit_wait_hours: float | None = None,`
add

```python
        accepted: CardNode | None = None,
```

(d) In the docstring of `preflight`, replace

```python
        `milestone_card` is the milestone as the tree read gave it, for every run.

```

with (keep every other docstring line as it is)

```python
        `milestone_card` is the milestone as the tree read gave it, for every run.

        `accepted` is the milestone's tree as the run's first, fresh preflight read it; only a resumed run without a story
        reads it, a fresh run and a resumed story run behaving as without it, whatever it holds. With it, a cycle in it
        raises `CensusOrderError` as one on the board does, and the `stack: ` refusals above judge only the stories the
        edits since touched, as `judged_stories` judges them, their lookups first; the other stories' texts of `unlinked`,
        then of `before_finished`, each in census order and after `on the board since the run started: `, are `warnings`,
        never a refusal. The shape check, the outside blockers, `built_work_problems` and the claims judge every story.
        Without `accepted` every story is judged in full and `warnings` is `()`.

```

(e) Replace the `_plan` call in `preflight`

```python
        plan, levels, tips, keys = self._plan(
            milestone_card, resumed, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
```

with

```python
        plan, levels, tips, keys, warnings = self._plan(
            milestone_card, resumed, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
            accepted=accepted,
        )
```

(f) In the final `return MilestonePreflight(...)` of `preflight`, after `            run_record=run_record,` add

```python
            warnings=warnings,
```

(g) Replace the whole method `_plan` (from `    def _plan(` to its last line
`        )` after `return self._stories.story_plan(`) with

```python
    def _plan(
        self, tree: CardNode, resumed: Run | None, roots: Sequence[CardNode], *, root: Path, base_branch: str,
        branch_prefix: str, accepted: CardNode | None,
    ) -> tuple[Census, list[list[PlannedStory]], list[dict[str, str]], list[str], tuple[str, ...]]:
        story_id = None if resumed is None else resumed.config.story_id
        if resumed is None or story_id is None:
            planned, recorded = _built(tree, resumed)
            touched: frozenset[str] | None = None
            if recorded is not None and accepted is not None:
                touched = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded).touched
            plan = flatten_milestone(planned, None if recorded is None else planned_branches(planned, recorded))
            levels = plan_levels(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            assert_card_shape(planned)
            assert_no_open_outside_blockers(roots, planned, plan.stories)
            warnings: tuple[str, ...] = ()
            if resumed is not None and recorded is not None:
                problems = built_work_problems(plan, resumed, _outside(roots, tree))
                if problems:
                    raise CardShapeError("built work: " + "; ".join(problems))
                warnings = self._stack_warnings(root, plan, recorded, touched, branch_prefix=branch_prefix)
            tips = story_tips(plan.stories, branch_prefix=branch_prefix, base_branch=base_branch)
            return plan, levels, tips, milestone_claims(tree.id, plan.stories, branch_prefix), warnings
        story_card = next((card for card in tree.children if card.id == story_id), None)
        if story_card is None:
            raise NotResumableError(
                f"run {resumed.id!r} runs story {story_id}, and milestone {tree.id} has no story card with that id"
            )
        plan, levels, tips, keys = self._stories.story_plan(
            tree, story_card, roots, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
        return plan, levels, tips, keys, ()

    def _stack_warnings(
        self, root: Path, plan: Census, recorded: RecordedWork, touched: frozenset[str] | None, *, branch_prefix: str,
    ) -> tuple[str, ...]:
        strict = plan if touched is None else _stories_in(plan, touched, inside=True)
        links = links_to_check(strict, recorded)
        broken = self._stories.unlinked(root, links, branch_prefix=branch_prefix) or before_finished(strict)
        if broken:
            raise CardShapeError("stack: " + "; ".join(broken))
        if touched is None:
            return ()
        rest = _stories_in(plan, touched, inside=False)
        known = [*self._stories.unlinked(root, links_to_check(rest, recorded), branch_prefix=branch_prefix), *before_finished(rest)]
        return tuple(_KNOWN + text for text in known)
```

(h) After the module function `_built` (before `def _outside`), add, with two blank lines around it:

```python
def _stories_in(census: Census, ids: frozenset[str], *, inside: bool) -> Census:
    return Census(census.milestone_title, [story for story in census.stories if (story.id in ids) is inside])
```

Without `accepted`, `touched` stays `None`, `strict` is the whole `plan`, and `_stack_warnings` makes exactly
today's call (`unlinked(root, links_to_check(plan, recorded), ...) or before_finished(plan)`) and returns `()`; a
fresh run never enters the `resumed is not None` branch and a story run never reaches it: no existing behavior moves.

- [ ] **Step 5: Run the new tests to verify they pass**

Run the same command as Step 3.
Expected: all PASS.

- [ ] **Step 6: Run both test files in full (every existing preflight test stays green)**

Run: `timeout 900 uv run pytest -q tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/services/test_milestone_preflight_service.py`
Expected: all PASS. If an existing test fails, stop and report: do not edit it.

- [ ] **Step 7: Lint and guards**

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: both clean. If `xarch` flags the two `self._stories.unlinked` lines or `_stories_in`, report the guard's
text; do not loosen a guard.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): the resume preflight warns of an untouched story's stack faults given the tree of the start"
```

---

### Task 3: a story `done` at the start stays closed unless it gained an open card

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (the `accepted_board` import;
  three lines of `_plan`; one docstring line)
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (four tests appended at the
  end of the file)

**Interfaces:**
- Consumes: from Task 2, `preflight(..., accepted=...)`, `_plan`'s `touched` lines, and the test helpers `start_of`,
  `a_done_story_with_an_open_card`; `closed_again(planned: CardNode, tree: CardNode, accepted: CardNode,
  gained: Collection[str]) -> CardNode` from `unlit.modules.runs.application.logic.accepted_board`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Append the tests**

Append at the very end of `tests/modules/runs/application/services/test_milestone_preflight_service.py`:

```python
def test_a_done_story_with_an_open_card_from_the_start_stays_closed():
    w = a_done_story_with_an_open_card()

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (pre.plan.stories[0].status, wave_ids(pre.levels), pre.warnings) == ("done", [[w.ids["Story 2"]]], ())


def test_a_story_that_was_open_at_the_start_and_is_done_now_with_an_open_card_is_planned():
    w = a_board(story(1, subtasks=2, first_status="done"))
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w, story_row(w, "Story 1"))
    start = start_of(w)
    marked(w, "Story 1", "done")
    today = resumed(w)

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (geometry(pre), census_of(pre), pre.plan.stories[0].status, pre.warnings) == (
        geometry(today), census_of(today), "in_progress", (),
    )


def test_a_done_story_that_gained_a_card_is_opened_and_its_old_open_card_is_planned_too():
    w = a_board(story(1, subtasks=2, status="done"))
    marked(w, "Story 1 subtask 2", "todo")
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w)
    start = start_of(w)
    s3 = added(w, [CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"])])["Story 1 subtask 3"]

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (wave_ids(pre.levels), [card_claim(each) in pre.keys for each in (w.ids["Story 1 subtask 2"], s3)]) == (
        [[w.ids["Story 1"]]], [True, True],
    )


def test_a_built_card_set_back_to_todo_opens_its_done_story_again():
    w = a_board(story(1, status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status="done"))
    start = start_of(w)
    marked(w, "Story 1 subtask 1", "todo")

    pre = accepted(w, partial(resumed, accepted=start))

    assert (wave_ids(pre.levels), census_of(pre)[w.ids["Story 1 subtask 1"]]) == (
        [[w.ids["Story 1"]]], ("todo", branch_of(w, "Story 1 subtask 1")),
    )
```

Why each expectation holds:

- Test 5: `Story 1` is `done` on the board now and in `start`, and its open subtask was open at the start and is not
  recorded, so it gained nothing: it stays `done`, in no level. Its first subtask's link is needed (the next is open)
  and its branch exists with no card before it: `probes(b1)` and no text.
- Test 6: `Story 1` was not `done` at the start, so `closed_again` leaves it; `built_tree` reads it `in_progress`, as
  a resume without `accepted` (`today`) plans it.
- Test 7: the added card is open and new, so `Story 1` gained a card and opens; both open subtasks are planned and
  claimed.
- Test 9: the subtask is recorded (its row is `done`) and open now, so the story gained a card; no finished subtask
  is left, so no git runs; the subtask keeps its recorded branch.

- [ ] **Step 2: Run the new tests to verify the RED one fails**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_preflight_service.py -k "stays_closed or done_now_with_an_open_card or gained_a_card or opens_its_done_story"`
Expected: `test_a_done_story_with_an_open_card_from_the_start_stays_closed` FAILS (`Story 1` reads `in_progress` and
is in the first level); the other three PASS already: they pin the cases `closed_again` must leave open.

- [ ] **Step 3: Implement the closed rule**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

(a) Change the import line

```python
from unlit.modules.runs.application.logic.accepted_board import judged_stories
```

to

```python
from unlit.modules.runs.application.logic.accepted_board import closed_again, judged_stories
```

(b) In `_plan`, replace

```python
            touched: frozenset[str] | None = None
            if recorded is not None and accepted is not None:
                touched = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded).touched
```

with

```python
            touched: frozenset[str] | None = None
            if recorded is not None and accepted is not None:
                judged = judged_stories(flatten_milestone(accepted), flatten_milestone(tree), recorded)
                planned, touched = closed_again(planned, tree, accepted, judged.gained), judged.touched
```

(c) In the docstring of `preflight`, replace

```python
        then of `before_finished`, each in census order and after `on the board since the run started: `, are `warnings`,
        never a refusal. The shape check, the outside blockers, `built_work_problems` and the claims judge every story.
```

with

```python
        never a refusal. A story `done` on the board now and in `accepted` that gained no open card reads `done` and is
        not planned. The shape check, the outside blockers, `built_work_problems` and the claims judge every story.
```

- [ ] **Step 4: Run the new tests to verify they pass**

Run the same command as Step 2.
Expected: all four PASS.

- [ ] **Step 5: Run both test files in full**

Run: `timeout 900 uv run pytest -q tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/services/test_milestone_preflight_service.py`
Expected: all PASS (every existing test unedited and green).

- [ ] **Step 6: Lint, guards and size**

Run: `uv run ruff check`, `uv run xarch check --strict`, and
`git diff -M --numstat HEAD~2 -- unlit tests` (the working tree against the commit before Task 1, since Tasks 1 and
2 are committed)
Expected: ruff and xarch clean; the changed lines (added plus deleted, plans not counted) about 300 or fewer. If
they pass 300, stop and report: the split is Tasks 1-2 as one card, Task 3 as the next.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "feat(runs): a story done at the run's start stays closed unless it gained an open card"
```

---

## Self-review against the spec

- `MilestonePreflight.warnings`, last field, docstring, frozen and equal by value: Task 1 (test 12).
- `preflight(..., accepted=None)` last keyword, read only for a resumed milestone run: Task 2 (signature, `_plan`
  gate `recorded is not None and accepted is not None`; `recorded` is `None` on a fresh run, a story run returns
  before); test 11.
- Steps 1-7 of the behavior: 1 `judged_stories` (Task 2, Task 3 adds `.gained`); 2 `closed_again` (Task 3); 3 flatten,
  levels, shape, outside blockers unchanged (Task 2 keeps them); 4 `built_work_problems` first, no git (test 8);
  5 touched lookup then `before_finished` (tests 2, 3, RF1, RF3); 6 untouched lookup in a second call, both groups
  always collected, prefix (tests 1, 4, RF2); 7 claims unchanged.
- Without `accepted`, nothing changes: `_stack_warnings` with `touched is None` makes today's call; test 10 and every
  existing test.
- Error table: cycle in `accepted` on a milestone resume (RF5), not read elsewhere (test 11), built work (test 8),
  touched link (tests 2, 3), touched open-before-finished (covered by the same `or before_finished(strict)` path as
  today), untouched faults (tests 1, 4, RF2), git failure propagates (unchanged `unlinked`, no catch added), claims
  after all (unchanged order).
- Docstrings of `MilestonePreflight` and `preflight` updated (Task 1 step 3, Task 2 step 4d, Task 3 step 3c).
- No new file, nothing stored, no file of the do-not-edit list touched.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 59dc8313 -->
