# 2.4 runs: what does not stop a pick, and a board that cannot be ordered — design spec

Card `fd9ed682`, plan key `live-board-3/watch-own-writes`, plan card 3.4 (this milestone's 2.4). Kind: behavior.
About 190 counted lines, code and tests together, in four existing files. Blocked by card 2.3 (`a3bcda7c`, the
plan watch).

## Goal

The plan watch never takes a text edit or one of the run's own writes for a change of the work. It stops the pick
(answers `False` and asks for a replan) when the board it reads cannot be ordered, and when an open card now stands
at the wrong depth (below a subtask), which no plan holds and so the comparison of pending work cannot see.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch: card 3.4 (line 290) and "Rules for every
card" (lines 45–86). Where the card text differs from either, the card wins.

- `R-TEXT` (line 212): a text edit alone asks for no replan. Pinned here by `test_a_retitled_card_stops_nothing`.
- `R-SAME` (line 228): a run whose board did not change writes what it writes today. A pick that stopped without a
  cause would replan in a loop; the four "stops nothing" tests guard against it.
- `R-ORDER` (line 211) and D4 (line 368): a `CensusOrderError` is a refused read of the board; the engine, not a
  lane, finds out what is wrong. So at a pick it is drift (`False`), not an exception.
- `R-ADD` (line 209): a card added to a running milestone is run by the same run; an open card added below a
  subtask must reach the replan so the shape check names it.
- Section 4, lines 312–316 (*Pending work*, *Drift*): pending work includes "the ids of the open cards below a
  subtask (cards at the wrong depth, which no plan holds)"; titles, descriptions and the statuses of stories and
  of the milestone are not part of it.
- Section 4, lines 322–327: the run writes statuses on cards it took (settled), on their ancestors by rollup
  (story statuses are not compared), on cards whose marks it repairs (settled, or a move between `todo` and
  `in_progress`, which is not compared), and `in_progress` on a story it opens again. No write of the run is drift.
- Section 6.1, lines 488–489: `misplaced(root) -> tuple[str, ...]` in `L/pending_work.py`, the ids of the open
  cards below a live subtask of a live story.
- Section 6.2, lines 531–536: a pick is `True` only when `drifted` finds no drift **and** `misplaced` of the two
  trees is equal; a `CensusOrderError` of the flatten is `False`; a `BoardError` propagates.
- Plan rules (lines 45–86) and the repository's `CLAUDE.md`: gates green with this card alone; no `#` comments;
  contract-only docstrings; every new public name reached by a test; nothing added to `tests/fakes/`; tests run
  real code wired as `bootstrap/` wires it; no sleeps or wall clock; nothing stored changes shape.

## Behavior

### `misplaced(root: CardNode) -> tuple[str, ...]` (new, `unlit/modules/runs/application/logic/pending_work.py`)

- `root` is a milestone node. Its children are stories; a story's children are subtasks.
- A story or subtask is *live* when its status is not out of play (`is_out_of_play`: `canceled`/`archived`, any
  case). A finished story (`done`/`merged`) is still live; so is a finished subtask.
- The result holds the ids of every card that is below a live subtask of a live story (at depth 3 or deeper under
  `root`) and is open, in tree order: depth first, a card before the cards below it, `children` lists as given.
- A finished card below a subtask is not named, but the open cards below it are.
- An out-of-play card below a subtask hides itself and every card below it, whatever their status. An out-of-play
  story or subtask hides everything below it in the same way.
- An unknown status is open (as `is_finished` reads it).
- Titles, descriptions and `blocked_by` are never read: two trees that differ only in text give the same ids.
- It never reports a story with no subtask (that problem stays with `misplaced_cards` and the shape check).
- `root` is not changed; the result is a new tuple, `()` when there is no such card.
- The walk matches `misplaced_cards` in `unlit/modules/runs/application/logic/misplaced_cards.py:6-39`, but that
  file's walk is private and returns texts: write a private walk over ids in `pending_work.py`. Do not import from
  or edit `misplaced_cards.py`.

### `PlanWatchService.pick` (changed, `unlit/modules/runs/application/services/plan_watch_service.py`)

Order of a pick that is not short-circuited by `asked`:

1. Read the held node's tree from the board (`board.tree(milestone.id, repo_dir=root)`). A `BoardError` propagates
   unchanged; `asked` and `taken` stay as they were.
2. Flatten the held node. A `CensusOrderError` here propagates unchanged, as today (the held node is always one a
   plan was made from, so it was flattened once already).
3. Flatten the tree read. A `CensusOrderError` here is drift: the answer is `False`, `asked` becomes true, nothing
   is taken, nothing stops being remaining.
4. Drift is also: `drifted(held census, read census, settled)` is true, **or** `misplaced(held node)` differs from
   `misplaced(tree read)`. Either one gives `False` with the same effects as step 3.
5. Otherwise, as today: a named `subtask_id` is taken and stops being remaining; `True`.

What is **not** drift, and must never stop a pick (the run's own writes and text edits):

- A title (or description) changed on any card: the milestone, a story or a subtask.
- `in_progress`, `done` or `canceled` written on a subtask a pick took and the plan will not build again (it is
  settled).
- A story's status written `done` (rolled up) and then `in_progress` or `todo` (opened again).
- A subtask that was not taken moved from `todo` to `in_progress` (what a mark repair writes).

The docstring of `pick` changes: it must state that a `CensusOrderError` of the tree read gives `False` and sets
`asked`, that a difference of `misplaced` between the held node and the tree read is drift too, and that a
`BoardError` of the read and a `CensusOrderError` of the held node propagate. The class docstring changes only if
it mentions what counts as drift (today it does not need to).

## Error paths

| Condition | Result | `asked` | `taken` |
|---|---|---|---|
| `asked` already true | `False`, board not read | true | unchanged |
| `board.tree` raises `BoardError` (milestone gone, unreadable board) | propagates | unchanged | unchanged |
| Held node cannot be ordered | `CensusOrderError` propagates | unchanged | unchanged |
| Tree read cannot be ordered (sibling cycle among stories or among one story's subtasks) | `False` | true | unchanged |
| `misplaced` differs | `False` | true | unchanged |
| Pending work differs | `False` (as today) | true | unchanged |

Any other exception propagates as today.

## Tests

### `tests/modules/runs/application/logic/test_pending_work.py` — unit tier

Why unit: `misplaced` is a pure function of one `CardNode`; a table pins every rule without a board. Build trees
with `a_card(id, status, children)` of `tests/modules/runs/builders.py:94` (title `card <id>`). One parametrized
test, `test_misplaced`, with these rows (ids exactly as named):

| id | tree under `m` | expected |
|---|---|---|
| `none` | `s1[t1 done, t2]`, `s2[t3]` | `()` |
| `an_open_card_below_a_subtask` | `s1[t1[x[y]]]`, `s2 done[t3[z in_progress]]` | `("x", "y", "z")` — tree order across stories, depth first, a done story still walked |
| `a_finished_one_is_not_named_but_the_cards_below_it_are` | `s1[t1 done[x done[y]], t2[w merged]]` | `("y",)` |
| `below_a_canceled_card_nothing_is_named` | `s1[t1[x canceled[y]], t2 archived[z]]`, `s2 canceled[t3[w]]` | `()` |
| `a_retitled_card_gives_the_same_ids` | the `an_open_card_below_a_subtask` tree with every node's title and description changed (`model_copy(update=...)`) | `("x", "y", "z")` |

### `tests/modules/runs/application/services/test_plan_watch_service.py` — service tier

Why service tier: the watch is a service over the real board; each test edits the board through the program's own
commands (`retitled`, `marked`, `added`, `deleted`, `blocked_into_a_cycle` of
`tests/modules/runs/application/wired.py`) on `two_stories()` (`A`: `a1` then `a2`, `a2` blocked by `a1`; `B`:
`b1`), so it proves the watch against what the board really returns after those writes. Use the file's helpers
`watching`, `held`, `ids`.

1. `test_a_retitled_card_stops_nothing`: retitle `M`, `A` and `a2`; `pick(a1)` and `pick(a2)` are `True`;
   `asked` false.
2. `test_a_status_written_on_a_taken_card_stops_nothing`, parametrized over `in_progress`, `done`, `canceled`:
   `pick(a1)` is `True`; `a1` marked with the status; `pick(a2)` is `True`; `asked` false.
3. `test_a_story_rolled_up_or_opened_again_stops_nothing`: `pick(a1)`, `pick(a2)`; both marked `done`; `A` marked
   `done`; `pick(b1)` is `True`; `A` marked `in_progress`; `pick(None)` is `True`; `asked` false.
4. `test_a_card_moved_from_todo_to_in_progress_stops_nothing`: `a2` (not taken) marked `in_progress`; `pick(a1)` is
   `True`; `asked` false.
5. `test_a_sibling_cycle_stops_the_pick`: `pick(a1)` is `True`; `blocked_into_a_cycle(w, "a1", "a2")`; `pick(b1)`
   is `False`, no exception; `asked` true; `taken == {a1}`.
6. `test_a_board_error_propagates`: the watch holds `M`; `deleted(w, "M")` so the board no longer has the milestone
   the watch names; `pick(a1)` raises `BoardError`; `asked` false, `taken` empty. It differs from the existing
   `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` (a node never on the board) by
   removing a real milestone after the watch was built; keep its statements different enough that `xarch`'s
   `no-duplicates` (four equal statements in two places) does not fire. If `delete` of the milestone cannot be
   done through `deleted`, stop and say so rather than editing the existing test.
7. `test_an_open_card_added_below_a_subtask_stops_the_pick`: `pick(a1)` is `True`; `added(w, [CardSeed("x",
   parent="a1")])`; `pick(a2)` is `False`; `asked` true; `taken == {a1}`.

Tests 1–4 are the guard against a replan without a cause (a loop). They are expected to pass on the code of 2.1
and 2.3 before any change of this card. **Stop, and say so, if one of them stops a pick**: a failure that comes
from `pending_work`/`drifted` reading something it must not (a title, a story status, a `todo`/`in_progress`
difference) is a defect of 2.1 (`unlit/modules/runs/application/logic/pending_work.py`); a failure that comes from
a taken card not being settled is a defect of 2.3 (`plan_watch_service.py`, `settled`). Name which.

No existing test or assertion is edited.

## Review Focus (for the planner)

The five inputs most likely to bite that the card's list does not exercise; each gets its test in the owning task:

1. A done card added below a subtask: not named by `misplaced`, so the pick stays `True`. Add a service test
   `test_a_finished_card_added_below_a_subtask_stops_nothing` (`CardSeed("x", parent="a1", status="done")`).
2. A misplaced card that was already there when the watch was built: equal on both sides, so no drift (only a
   *difference* stops). Add a service test `test_a_misplaced_card_already_held_stops_nothing`: add `x` below `a1`,
   then build the watch, then `pick(a2)` is `True`.
3. A misplaced card that is canceled since the watch was built: `misplaced` differs, so `False` (a replan, which
   then plans cleanly). Covered by the unit row `below_a_canceled_card_nothing_is_named` and the rule of step 4;
   no extra test.
4. A cycle among stories (not subtasks) of the tree read: also a `CensusOrderError`, also `False`. Covered by the
   same code path as test 5; no extra test.
5. A pick after a `False` for a cycle reads nothing until `replanned` (sticky `asked`). Covered by the existing
   `test_once_one_pick_stopped_every_pick_stops_until_replanned`; assert `asked` in test 5 only.

Items 1 and 2 add about 20 lines; drop item 2 first if the card nears 300 changed lines.

## Out of scope

- `settle()` and the after-escalation behavior of the watch (card 2.5, design D10).
- Acting on drift: the replan, the shape check that names the misplaced card, the wait and escalation of D4
  (cards 4.x).
- Any change to `misplaced_cards.py`, `flatten_milestone.py`, `order_siblings.py` or the files the card lists as
  not to edit (`unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `recorded_work.py`,
  `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, the services named in the card).
- No new field, table, event kind, run status, command, option or exit code.

## Hand-off to the planner

- Files: the four the card lists, nothing else. No file is created, so `xarch where` is only a check.
- New imports in `pending_work.py`: `is_out_of_play` (`logic/card_status.py`), `CardNode`
  (`unlit.modules.runs.domain.published`). In `plan_watch_service.py`: `misplaced`, `CensusOrderError`
  (`unlit.modules.runs.domain.errors`). In the service test: `retitled`, `deleted`, `blocked_into_a_cycle`.
- Steps run only: `uv run pytest -q tests/modules/runs/application/logic/test_pending_work.py
  tests/modules/runs/application/services/test_plan_watch_service.py`, `uv run ruff check`,
  `uv run xarch check --strict`. Never the whole suite in a step.
- Stop and report if the change would pass 300 changed lines (`git diff -M --numstat`); it would split between
  the `misplaced` function with its table (one card) and the service changes with their tests (the other).
