# 2.2 runs: what changed between two plans — design spec

Card `e69b2480`, plan key `live-board-3/plan-changes`, plan card 3.2 (this milestone's 2.2). Kind: behavior.
About 110 counted lines, added to two files that card 2.1 created.

## Goal

One pure function names the cards a new plan adds and the cards it drops, so that the notice of a replan
(`board_replan`, with the keys `added` and `removed`) can tell what changed.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch, card 3.2 and "Rules for every card" (lines
45–75).

- Section 6.1 (lines 489–492): `plan_changes(before, after, taken) -> {"added": [ids], "removed": [ids]}` lives in
  `L/pending_work.py` (`L` = `unlit/modules/runs/application/logic`), over two censuses of **plans**: `added` are
  the remaining subtasks of `after` that `before` does not hold at all; `removed` the remaining subtasks of
  `before`, not taken, that are not remaining in `after`.
- Section 7 (line 747): the notice `board_replan` carries the extra keys `added` and `removed`; no new event kind
  (line 743). This card gives only the values; who records the notice is card 4.4.
- Section 6.2 (line 584): the replan writes `board_replan` "with `plan_changes`", so the result is the notice's
  payload as is: a plain `dict` whose values are plain `list`s of ids (JSON-ready).
- `R-ADD` (line 209): a card added to a running milestone is run by the same run. `added` names the added cards the
  new plan will build. An added card that is already finished is planned as a link (R-ADD) but is not remaining,
  so it is not in `added` (the card's definition wins, card text: "where it differs ... this card is right").
- `R-CANCEL` (line 210): a card or story canceled or archived before it starts is never driven. Such a card stops
  being remaining, so it is `removed` unless taken.
- Section 4 (lines 308–310): a taken card is one the run has started or built; it is never named `removed` here,
  since its leaving is not a change the notice reports.
- Plan rules (lines 47–75): gates green with the card alone; no `#` comments; contract-only docstrings; the new
  public name is reached by a test (`dead-code.untested`); no `_name` imported across modules; tests run real code,
  nothing added to `tests/fakes/`.

## Inputs (existing, not changed)

- `Census`, `StoryPlan`, `SubtaskPlan` in `unlit/modules/runs/domain/census.py` (lines 16–45).
- `remaining_subtasks(story)` in `unlit/modules/runs/application/logic/story_doneness.py:18`: the story's subtasks
  that are neither finished (`done`/`merged`, any case) nor out of play (`canceled`/`archived`, any case), in census
  order; `[]` when the story itself is finished (closed).
- `unlit/modules/runs/application/logic/pending_work.py` already holds `PendingWork`, `pending_work`, `drifted` and
  the private `_finished_ids` (card 2.1). They are not changed.

## Behavior

Add to `unlit/modules/runs/application/logic/pending_work.py` (part `application/logic/` of module `runs`: pure, no
I/O, no clock; may import the module's `application/logic/` and `domain/`, and `kernel`):

### `plan_changes(before: Census, after: Census, taken: Collection[str]) -> dict[str, list[str]]`

Definitions, all matched by subtask id across the whole census (the story a subtask sits under does not matter):

- *held(c)*: the ids of every subtask of every story of `c`, whatever the subtask's or the story's status.
- *remaining(c)*: the ids of `remaining_subtasks(story)` for every story of `c`.

Result:

- `added` = sorted ids in *remaining(after)* and not in *held(before)*.
- `removed` = sorted ids in *remaining(before)*, not in `taken`, and not in *remaining(after)*.
- The result is a new `dict` with exactly two keys, in the order `added`, `removed`; each value is a new `list` of
  `str`, sorted ascending, without duplicates. Two equal censuses give `{"added": [], "removed": []}`.

Consequences a caller can rely on:

- A card that moves to another story and stays remaining is in neither list.
- A card under a story that `after` holds closed (finished) is never `added`, even when the card itself is open.
- A card `before` held in any status (finished, out of play, or under a closed story) and that `after` holds as
  remaining is not `added`: "does not hold at all" means absent from `before`.
- A remaining card of `before` that `after` holds finished, out of play, under a closed story, or not at all is
  `removed`, unless its id is in `taken`.
- `taken` only narrows `removed`; it never changes `added`. It may be any collection (set, frozenset, list, tuple)
  and may hold ids on neither census; those are ignored.
- Titles, branches, `blocked_by`, order of stories and subtasks, and the milestone title are never read; changing
  them changes nothing in the result.
- No argument is changed. Any two censuses give a result; there is no error path.

Docstring (contract only, in the style of the file): what `added` and `removed` hold, sorted, key order, that
`taken` narrows only `removed`, that no argument is changed.

## Tests

All in `tests/modules/runs/application/logic/test_pending_work.py`, tier **unit** (the function is pure logic in
`application/logic/`; the tier of that file and of `xarch where` for it). Built with the existing helpers `a_board`
/ `the_base` / `a_card` of that file and `tests/modules/runs/builders.py`, so the censuses come from the real
`flatten_milestone`; a row that needs a status `flatten_milestone` drops may build the `Census` directly with
`a_story_plan` / `a_subtask_plan`. Nothing is added to `tests/fakes/`.

One table `PLAN_CHANGE_ROWS`, parametrized `before, after, taken, expected`, and one test function
`test_plan_changes` that asserts `plan_changes(before, after, taken) == expected` and
`list(plan_changes(before, after, taken)) == ["added", "removed"]` (key order). Rows (ids exactly these):

| id | before | after | taken | expected |
|---|---|---|---|---|
| `none` | the base | the base | `set()` | `{"added": [], "removed": []}` |
| `added` | the base | the base with new open cards `t5`, `t4` in an open story | `set()` | `added == ["t4", "t5"]` (sorted), `removed == []` |
| `removed` | the base | the base with an open card dropped (absent, or `canceled`) | `set()` | `added == []`, `removed == [<that id>]` |
| `moved_is_neither` | the base | an open card moved to another open story | `set()` | both empty |
| `a_card_under_a_story_the_plan_keeps_closed_is_not_added` | the base | a new open card under a story whose status is `done` | `set()` | both empty |
| `a_taken_card_is_not_removed` | the base | an open card dropped | `{<that id>}` (or a list with an unknown id too) | both empty |

The table and test are the whole test change; existing tests and assertions are not edited.

Review-focus rows the planner may add to the same table (same function, same tier), because they pin
consequences above that the six named rows do not: a card held finished in `before` and set back to `todo` in
`after` is not `added`; a remaining card whose story `after` closes is `removed`; statuses in another case
(`DONE`, `Merged`) read as finished.

## Out of scope

- Who records the `board_replan` notice and when (card 4.4); the replan service (section 6.2).
- `misplaced(root)` of section 6.1 (another card); `drifted` and `pending_work` (card 2.1, not changed).
- Any stored shape: no new field, event kind, status, command, option or exit code. `census.py`,
  `story_doneness.py` and every file the card lists as forbidden are not edited.

## Stop conditions

- The function needs the board's tree (`CardNode`) rather than two `Census` values: stop and say so. It does not;
  everything it reads is on `Census`.
- The change would pass 300 changed lines (`git diff -M --numstat`): stop and say where it would split.
- An existing test fails: stop and report it.
