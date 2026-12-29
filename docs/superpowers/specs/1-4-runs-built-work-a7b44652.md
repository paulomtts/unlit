# 1.4 runs: built work that moved is a problem

Card `a7b44652`, plan key `live-board-2/built-work`, plan task A3 (its `built_work_problems` half; `StackLink` and
`links_to_check` are a sibling card). Blocked by card `7cdd347d` (1.3, `built_tree`, on `HEAD` as commits `1b6bf95d`
and `316b2795`).

## Goal

One pure function in a new `unlit/modules/runs/application/logic/built_work.py`:

```
built_work_problems(census: Census, run: Run, elsewhere: Collection[str]) -> list[str]
```

It names, as one text each, every way the new plan `census` would put a card that `run` built somewhere its work
would be lost. `elsewhere` holds the ids of the board's cards outside the milestone. It reads no board, run store, git
or clock, raises nothing of its own, and changes none of its arguments.

## Inherited constraints

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
(read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
on the same branch. Line numbers are of those files on that branch.

| Constraint | Source |
| --- | --- |
| A plan in which a built card is under another story or milestone, follows another card than its recorded base names (first card excepted), or stands after an open card of its story, is refused (`R-BUILT`). | spec requirements table, line 99; D11, lines 362-371 |
| A built card set back to `todo` is judged: an open card before built work is refused, the card set back included. | D11, lines 368 and 374-375 |
| A built card set back to `todo` with no built card after it is built again, not refused. | D11, lines 377-378 |
| Compare by short id, not by branch name: a card before it renamed since does not refuse. | D11, lines 380-382; spec line 816 (N4) |
| A built card no longer on the board, or canceled and not kept (so absent from the census), is not judged. | D11, lines 381-382; spec line 817 (N4) |
| The first card of a story may change its base (its root moves with blocker stories). | D11, lines 384-388 |
| `built_work_problems(census, run, elsewhere) -> list[str]`, `elsewhere` = board ids outside the milestone. | spec §6.1, lines 457-458; plan Task A3, lines 161-178 |
| The four problem texts, verbatim. | plan Task A3, lines 166-176; the card |
| Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card; no edit of `domain/models.py`, `runstore/domain/` or the four named board services; no event kind, status, command or exit code. | plan "Global constraints", lines 32-57; repository `CLAUDE.md` lines 9-44 |

Where this card differs from the parent spec or plan, this card is right. It adds one precision the parent leaves
open: a card with several open cards before it, and the order of the answer (both under "Behaviour").

## Words

- **Open** (a census subtask): status neither finished (`done`, `merged`) nor out of play (`canceled`, `archived`),
  in any case: `not is_finished(s) and not is_out_of_play(s)` from
  `unlit/modules/runs/application/logic/card_status.py`. `_is_open` in `built_tree.py` is private and is not imported.
- **Built card**: a `SubtaskRun` whose `status` is exactly `"done"` (the run's `Status` literal), in a `StoryRun` of
  `run.stories` whose `card_id` is not `INTEGRATE_STORY_ID` (`unlit/modules/runs/domain/integration.py:4`).
- **Its row story**: the `card_id` of the `StoryRun` that holds the row.
- **Its census story**: the `StoryPlan` of `census` whose `subtasks` hold a `SubtaskPlan` with the card's id.
- **The card before it**: the `SubtaskPlan` immediately before it in its census story's `subtasks`.

## Behaviour

Walk `run.stories` in order, skip the `integrate` story and every story row whose `card_id` is not the id of a
`StoryPlan` of `census` (a story the plan leaves out is not judged). In each kept story row, walk its subtask rows in
order and judge each built card. For a built card, the **first** of these that is true decides; the rules after it are
not evaluated:

1. **Elsewhere.** Its id is in `elsewhere`. Answer:
   `card <id>, which this run built under story <story id>, is now under another milestone; move it back`
2. **Not in the plan.** Its id is under no story of `census` (it left the board, or was canceled and not kept). No
   answer; the card is not judged.
3. **Another story.** Its census story's id differs from its row story. Answer:
   `card <id>, which this run built under story <story id>, is now under story <other id>`
4. **After an open card.** At least one open subtask stands before it in its census story (in the row story, by 3).
   For each such open card, in census order, that no earlier answer has named yet, answer:
   `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`
   An open card is named once, with the first built card after it **in census order** that this rule reaches. A built
   card whose open cards before it were all named already answers nothing, and rule 5 is still not evaluated for it.
5. **Moved base.** It is not the first subtask of its census story, and its row's `base_branch` does not end with
   `short_id(<the card before it>.id)` (`unlit/kernel/logic/short_id.py`). Answer:
   `card <id> was built on <row base_branch> and the board now puts it after card <id before>`

(Rules 1, 3, 4, 5 are the card's rules 1-4; rule 2 is the card's "not judged" sentence placed where it must sit: after
`elsewhere`, before the others.)

In the texts, `<id>` is the built card's id, `<story id>` its row story, `<other id>` its census story, `<open id>`
the open card's id, `<id before>` the card before it's id, `<row base_branch>` the row's `base_branch` as stored. Ids
are the full card ids as they appear in `census`/`run`/`elsewhere`, not short ids.

**Order of the answer.** Answers are emitted while walking: story rows in `run.stories` order, subtask rows in row
order; the rule-4 answers of one built card in census order of their open cards. Since rule 4 names "the first built
card after it in census order", an implementation that emits rule-4 texts at the named built card's row gives this
order. `[]` when nothing is answered.

**Consequences the tests pin:**

- A built card set back to `todo` is a built card (its row is `done`) and is judged like any other; it is also an
  open card for the built cards after it.
- A built card set back to `todo` with no built card after it answers nothing (by rules 4 and 5 it is judged like a
  card in place).
- The first card of a story never gets rule 5, whatever its base.
- A card the census keeps as `done` because `built_tree` kept it (a canceled card another card was built on) is not
  open, so the card built on it passes rule 5 by its short id.
- A built card whose card before it was renamed since passes rule 5: only the short id is compared, never the title or
  the whole branch name.
- One built card gets texts from at most one of rules 1, 3, 4, 5 (rule 4 may give it several texts, one per open card,
  all of the same rule). The card's stop condition ("two of the four rules give two texts for one card") is therefore
  not met. A built card set back to `todo` can still appear in two texts: as the judged card of its own rule-5 text,
  and as the open card of a later built card's rule-4 text; these are two judgements, of two different cards.

### Error paths

None of its own. `short_id` raises `ValueError("not a card id: ...")` for a census id that is not a card UUID; the
function lets it propagate (census ids are card ids on every real path). Nothing else can fail on well-formed
`Census`/`Run` values.

## Tests

One new file, `tests/modules/runs/application/logic/test_built_work.py`, **unit tier**: the function is pure logic under
`application/logic/` (`xarch where` places its test beside the other `logic/` unit tests); no wiring, store, git or
clock is involved, so a higher tier would add nothing. One table, `pytest.mark.parametrize` with
`pytest.param(..., id=<name>)`, in the style of `test_recorded_work.py` and `test_built_tree.py`. Each row gives a
census, a run and `elsewhere`, and the exact expected list.

Builders from `tests/modules/runs/builders.py`: `a_plan_id(n)` (real UUIDs whose first eight hex digits differ),
`a_plan_subtask(n, status)`, `a_plan_story(n, subtasks, status)`, `a_subtask_run`, `a_story_run`, `a_run`; `Census(...)`
directly. A row's `base_branch` is set with `model_copy(update={"base_branch": ...})` (as `a_row` in
`test_recorded_work.py`) and always ends with the short id of the card it was built on, e.g.
`f"m1/task-{short_id(a_plan_id(11))}"`; a story's first row is based on `"main"` or a story root. Nothing is added to
`tests/fakes/`. Story `1` has subtasks `11, 12, ...`, story `2` subtasks `21, ...`.

| id | given | expected |
| --- | --- | --- |
| `nothing_built` | rows `started`/`pending` only (or none) | `[]` |
| `built_cards_in_place` | census `11 done, 12 done, 13 todo`; rows 11 on main, 12 on 11, both `done` | `[]` |
| `an_open_card_put_before_a_built_one` | census `11 done, 14 todo, 12 done`; rows 11, 12 on 11 `done` | one rule-4 text: open `14`, built `12` |
| `a_built_card_set_back_to_todo_before_a_built_one` | census `11 todo, 12 done`; rows 11, 12 on 11 `done` | one rule-4 text: open `11`, built `12` |
| `a_built_card_set_back_to_todo_with_none_after_it` | census `11 done, 12 todo`; rows 11, 12 on 11 `done` | `[]` |
| `two_built_cards_swapped` | census `12 done, 11 done`; rows 11 on main, 12 on 11 `done` | one rule-5 text for `11` (exact text below) |
| `a_built_card_moved_to_another_story` | census story 1 `11`, story 2 `21, 12`; rows story 1: 11, 12 `done` | one rule-3 text: `12`, story 1, other story 2 |
| `a_built_card_moved_to_another_milestone` | census story 1 `11`; `elsewhere` holds 12; rows 11, 12 `done` | one rule-1 text: `12`, story 1 |
| `a_built_card_that_left_the_board_is_not_judged` | census `11`; rows 11, 12 `done`; 12 nowhere | `[]` |
| `a_story_that_left_the_plan_is_not_judged` | census story 1 `11 done, 21 todo` only (story 2 left the plan, its card 21 moved under story 1 and set to `todo`); rows story 2: 21 `done` | `[]` (story 2's rows are skipped) |
| `the_first_card_may_change_its_base` | census `11 done, 12 done`; row 11 `done` on `m1/task-<short of another story's tip>` | `[]` |
| `a_kept_canceled_card_keeps_the_next_ones_place` | census `11 done, 12 done, 13 done` where 12 is a kept canceled card (`built_tree` reads it `done`); rows 11, 12 on 11, 13 on 12 | `[]` |
| `the_card_before_was_renamed_since` | census `10 done` (finished by an earlier run, no row, title changed), `11 done`; row 11 on `m0/task-old-title-<short 10>` | `[]` |
| `a_row_built_around_a_canceled_card` | rows 11, 12 on 11, 13 on 11, all `done`; census `11, 13 done, 14 todo` (12 canceled, not kept, so absent) | `[]` |

For `two_built_cards_swapped`, the exact text is `card <11> was built on main and the board now puts it after card
<12>` (ids in full); card 12 is now first in its census story, so rule 5 does not judge it.

### Review focus (inputs the table does not pin; the planner adds a row for each to the table)

1. Two open cards before one built card: two rule-4 texts, in census order, both naming that built card
   (`two_open_cards_before_a_built_one`).
2. One open card before two built cards: one rule-4 text naming the first built card in census order; the second built
   card answers nothing and gets no rule-5 text even if its base moved (`one_open_card_before_two_built_ones`).
3. Problems in two stories: the answer follows `run.stories` order (`problems_follow_the_row_order`).
4. The `integrate` story row with `done` rows whose card ids are story ids of the census: never judged
   (`the_integrate_story_is_not_judged`).
5. A card in both `elsewhere` and the census (board inconsistency): rule 1 wins, one text
   (`elsewhere_wins_over_the_plan`). Mixed-case `Done`/`Merged` census statuses count as finished, not open.

## Out of scope

- Raising the refusal (`CardShapeError("built work: ...")`), joining the texts, and calling the function from the
  preflight or `unlit resume` (card 1.7).
- `StackLink` and `links_to_check` (D12): sibling card of plan task A3.
- Computing `elsewhere` from the board, and building the census with `built_tree`/`flatten_milestone` (other cards).
- Any edit to `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`; any new event kind, run status, command
  or exit code.

## Stop conditions

- Two of the rules give two texts for one judged card: cannot happen with first-true evaluation (see above); if an
  implementation finds it can, stop and report.
- The change passes 300 changed lines (`git diff -M --numstat`), or an existing test fails: stop and report.

## For the planner

- Files: create `unlit/modules/runs/application/logic/built_work.py` and
  `tests/modules/runs/application/logic/test_built_work.py`; nothing else. Estimate about 40 lines of code and 180 of
  tests.
- One task: the function and its test file together (a new `logic/` file without its test fails
  `guards.dead-code.untested`).
- Run `uv run xarch where unlit/modules/runs/application/logic/built_work.py` first. Import only from
  `unlit/kernel/logic/short_id.py`, `unlit/modules/runs/domain/` (`census`, `models`, `integration`) and
  `unlit/modules/runs/application/logic/card_status.py`.
- Precompute from `census`: card id → census story id, card id → the card before it (or `None`), card id → the open
  cards before it. Keep a set of open ids already named for rule 4.
- The public function gets a contract-only docstring stating the rules, the texts, the order and "not judged"; helpers
  are private (`_name`) and stay in this file.
- Follow the plan format of the writing-plans methodology (header, Global Constraints from the table above, Review
  Focus with the five lines above, TDD steps). The table ids are exactly the card's fourteen plus the five above.
