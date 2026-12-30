# 2.1 runs: has the board's pending work changed — design spec

Card `ff1d01f2`, plan key `live-board-3/pending-work`, plan card 3.1 (this milestone's 2.1). Kind: behavior.
About 230 counted lines in two new files.

## Goal

One pure rule says whether the work still to do differs between two readings of the board, so that a later card can
replan a running milestone when, and only when, a person changed what is left to build.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file.

- **Pending work** (section 4, lines 312–315): per story in play, in order, its id, its `blocked_by`, and the ids of
  its subtasks that are not settled, each with whether it is finished. A story with no such subtask is still listed.
  Titles, descriptions and the statuses of stories and of the milestone are not part of it.
- **Settled** (section 4, lines 308–311): a settled card is never compared; the cards finished in both boards
  compared are settled.
- **Drift** (section 4, line 316): the pending work of the board differs from that of the board read for the plan in
  force.
- **No exceptions for the run's own writes** (section 4, lines 322–327, and D2, lines 342–345): the run writes only
  statuses on taken cards, rollups on stories, repaired marks and `in_progress` on reopened stories; none of these may
  count as drift, and the rule must reach that without a list of exceptions. A fingerprint of the tree with such a
  list is the rejected design.
- **Text is not compared** (D2, line 344; requirement `R-TEXT`, line 212): a lane reads a card's text when it starts.
- `R-ADD` (line 209): an added card, also one already finished, is new pending work.
- `R-CANCEL` (line 210): a card or story canceled or archived before it starts leaves the pending work.
- `R-ORDER` (line 211): order and stacking (`blocked_by`) of unstarted work are part of pending work.
- Section 6.1 (lines 487–490) places `pending_work` and `drifted` in `L/pending_work.py`, `L` being
  `unlit/modules/runs/application/logic/`.
- Where the card differs from the design, the card is right (card text). The card narrows pending work to what a
  `Census` carries: the design's "open cards below a subtask" (section 4, lines 313–314) is the separate
  `misplaced(root)` of section 6.1 and is not part of this card.

## Inputs (existing, not changed)

- `Census`, `StoryPlan`, `SubtaskPlan` in `unlit/modules/runs/domain/census.py`. `StoryPlan.blocked_by` is a
  `list[str]`; `Census.stories` and `StoryPlan.subtasks` are in execution order.
- `is_finished(status)` in `unlit/modules/runs/application/logic/card_status.py:12`: True for `done` or `merged`, in
  any case.
- `flatten_milestone(root)` in `unlit/modules/runs/application/logic/flatten_milestone.py:9`: drops out-of-play
  (`canceled`, `archived`) cards and stories at any depth and the story edges pointing at them; reads `blocked` as
  `todo`. This is why a canceled card or story simply vanishes from a census.

## Behavior

New file `unlit/modules/runs/application/logic/pending_work.py` (`xarch where`: part `application/logic/` of module
`runs`, pure, no I/O, no clock; may import the module's `application/logic/` and `domain/`, and `kernel`).

### `PendingWork`

A public module-level alias, written with the `type` statement (Python 3.13, as in
`unlit/modules/planning/application/logic/structure_rule.py:10`):

```
type PendingWork = tuple[tuple[str, tuple[str, ...], tuple[tuple[str, bool], ...]], ...]
```

Each entry is one story: its id, its `blocked_by` ids in the census's order, and its subtasks as `(id, finished)`
pairs, where `finished` is `is_finished(subtask.status)`.

### `pending_work(census: Census, settled: Collection[str]) -> PendingWork`

- One entry per story of `census.stories`, in that order. **Every story is listed**, also one whose subtasks are all
  in `settled` or that has no subtask; its subtask tuple is then `()`.
- The subtask tuple holds, in the census's order, each subtask whose id is not in `settled`.
- Reads only story ids, story `blocked_by`, subtask ids and subtask statuses. Never reads a title (story or
  milestone), a branch, or a story's status.
- Ids in `settled` that are not on the board are ignored. `settled` may be any collection (set, frozenset, list,
  tuple). Neither argument is changed.
- The result is an immutable tuple, comparable with `==`.

### `drifted(before: Census, after: Census, settled: Collection[str]) -> bool`

- Let *both-finished* be the ids of the subtasks that are finished (`is_finished`) in `before` **and** in `after`,
  matched by id across the whole census (the story a subtask sits under does not matter).
- Returns `pending_work(before, S) != pending_work(after, S)` with `S` = `settled` ∪ *both-finished*.
- A subtask finished in only one of the two (absent from the other, or unfinished there) is **not** left out.
- Symmetric: `drifted(a, b, s) == drifted(b, a, s)`. Neither census nor `settled` is changed.
- No error path: any two censuses give a bool.

### What must hold (each pinned by a row below)

| Change between `before` and `after` | Drift |
|---|---|
| Title or description of a subtask, a story or the milestone | no |
| Status of a story or of the milestone | no |
| Any status written on a settled card, `canceled` included | no |
| A card added, also one added already finished | yes |
| A card that was finished and not settled, canceled since | yes |
| A story canceled, also when every card of it is settled | yes |
| A card canceled, set done by hand, moved, reordered; a story edge added; a story added with no card | yes |

These follow from the definition alone: no row needs a special case for what the run writes. If an implementation
finds one does, it stops and says so (card stop condition).

## Tests

One new file, `tests/modules/runs/application/logic/test_pending_work.py`, **unit tier**: both functions are pure
over domain objects, so a unit test reaches every branch without wiring; `xarch where` names this file as the unit
test of `pending_work.py`. Plain functions, `@pytest.mark.parametrize` tables with `pytest.param(..., id=...)`, no
classes, no comments. Nothing is added to `tests/fakes/` or `tests/modules/runs/builders.py`.

**Building censuses.** Rows about a status (cancel, done, rollup) build card trees with `a_card` from
`tests/modules/runs/builders.py:94` and `a_tree(*stories)` = `a_card("m", "in_progress", list(stories))` (as in
`tests/modules/runs/application/logic/test_built_tree.py:13`), then `flatten_milestone`. Rows about order, edges or
membership may build a `Census` directly with `a_story_plan` and `a_subtask_plan`
(`tests/modules/runs/builders.py:56-70`). `CardNode` is a pydantic model: change a title or description with
`node.model_copy(update={...})`, not `dataclasses.replace`. Sibling order in a tree follows `order_siblings`
(created_at, then id), so a swap is easiest as a direct `Census`.

**The base board** used by most `drifted` rows: story `s1` (`in_progress`) with `t1` `done` and `t2` `todo`; story
`s2` (`todo`, `blocked_by` `s1` where the row builds a direct census) with `t3` `todo`. Default `settled` = `{"t1"}`.

### `test_drifted` — one table, `(before, after, settled, expected)`

| id | after (vs the base) / setup | settled | expected |
|---|---|---|---|
| `the_same_board` | the base, read twice | `{t1}` | False |
| `a_card_added` | `t4` `todo` added under `s2` | `{t1}` | True |
| `a_card_added_already_finished_differs` | `t4` `done` added under `s2` | `{t1}` | True |
| `a_card_canceled` | `t3` `canceled` | `{t1}` | True |
| `a_card_set_done_by_hand` | `t2` `done` | `{t1}` | True |
| `two_cards_swapped` | direct census: `s2` subtasks `[t3, t4]` → `[t4, t3]` | `{t1}` | True |
| `a_card_moved_to_another_story` | `t3` moved under `s1` | `{t1}` | True |
| `a_story_edge_added` | direct census: `s2` `blocked_by` `[]` → `["s1"]` | `{t1}` | True |
| `a_title_changed_is_the_same` | title and description changed on `t2`, `s1` and the milestone | `{t1}` | False |
| `a_settled_card_set_done_is_the_same` | before `t2` `in_progress`, after `t2` `done` | `{t1, t2}` | False |
| `a_settled_card_canceled_is_the_same` | `t2` `canceled` | `{t1, t2}` | False |
| `a_story_rolled_up_to_done_is_the_same` | before `s1` `in_progress`, `t1`/`t2` `done`; after `s1` `done` | `{t1, t2}` | False |
| `a_story_set_in_progress_is_the_same` | `s2` `todo` → `in_progress` | `{t1}` | False |
| `a_done_story_with_a_new_card_differs` | before `s1` `done` with `t1`,`t2` `done`; after adds `t5` `todo` under `s1` | `{t1, t2}` | True |
| `a_finished_card_canceled_since_differs` | before `t2` `done`; after `t2` `canceled` | `{t1}` | True |
| `a_story_canceled_whose_cards_are_all_settled_differs` | `s1` `canceled` | `{t1, t2}` | True |
| `a_story_added_with_no_card_differs` | story `s3` with no children added | `{t1}` | True |

Two more rows in the same table, from the review focus below:

| id | setup | settled | expected |
|---|---|---|---|
| `a_card_finished_in_both_is_left_out` | before `t2` `done`, after `t2` `Merged` (a card done by hand and merged, never settled) | `{t1}` | False |
| `the_settled_ids_may_be_a_list_with_unknown_ids` | `the_same_board` with `settled` = `["t1", "gone"]` | list | False |

A separate test `test_drifted_is_symmetric` runs every row of the table with `before` and `after` swapped and
expects the same answer (parametrize over the same rows).

### `test_pending_work` — exact values, annotated `PendingWork`

| id | census | settled | expected |
|---|---|---|---|
| `a_story_with_no_card_left_is_still_listed` | `s1` with `t1` `done`, `t2` `todo`; `s2` with no subtask | `{t1, t2}` | `(("s1", (), ()), ("s2", (), ()))` |
| `the_order_is_the_censuss` | direct census, stories `[s2, s1]`, `s2` `blocked_by` `["x", "s1"]`, `s2` subtasks `[b "Merged", a "in_progress"]`, `s1` subtasks `[c "DONE"]` | `()` | `(("s2", ("x", "s1"), (("b", True), ("a", False))), ("s1", (), (("c", True),)))` |

Plus a separate test `test_pending_work_ignores_text_and_story_status` (not a table row): two direct censuses that differ only in story status, story
title, subtask title, subtask branch and milestone title give equal `pending_work` results.

The test names `PendingWork` (as the annotation of the expected values), so every public name is reached
(`dead-code.untested`).

## Review focus

1. A card finished in both boards but never settled (done by hand, then merged): it must not count as drift, and it
   must be left out by id even if it moved story — pinned by `a_card_finished_in_both_is_left_out`.
2. `settled` handed as a list or holding ids no longer on the board: no error, no drift — pinned by
   `the_settled_ids_may_be_a_list_with_unknown_ids`.
3. Status case: `Merged`, `DONE` count as finished — pinned in `the_order_is_the_censuss` and `a_card_finished_in_both_is_left_out`.
4. Direction: swapping `before` and `after` gives the same answer — `test_drifted_is_symmetric`.
5. Non-status fields (branch, titles, story status) never leak into the comparison —
   `test_pending_work_ignores_text_and_story_status`.

## Out of scope

- Naming what changed between two plans (`plan_changes`, card 2.2).
- Reading the board, the services that call `drifted`, lanes, picks and replans (card 2.3 and story 4).
- `misplaced(root)` (open cards below a subtask), and computing `settled` from a run's rows.
- Any change to `census.py`, `card_status.py`, `flatten_milestone.py`, the builders or `tests/fakes/`; any stored
  shape, command, option or exit code.

## Files

- Create: `unlit/modules/runs/application/logic/pending_work.py` (about 40 lines).
- Create: `tests/modules/runs/application/logic/test_pending_work.py` (about 190 lines).

## Checks for the step

- `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gates.
