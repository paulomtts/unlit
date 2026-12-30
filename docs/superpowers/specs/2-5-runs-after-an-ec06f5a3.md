# 2.5 runs: after an escalation the watch stops asking — design spec

Card `ec06f5a3`, plan key `live-board-3/watch-settled`, plan card 3.5 (this milestone's 2.5). Kind: behavior.
About 140 counted lines, code and tests together, in two existing files. Blocked by card 2.4 (`fd9ed682`, what does
not stop a pick).

## Goal

A run that will end `escalated` lets its healthy stories finish on the plan they have. Once one lane escalated, no
replan can come in this run, so a pick that yields for drift would only stop the other stories for nothing; the
`unlit resume` that follows plans from the board. `PlanWatchService.settle()` puts the watch in that state.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch: card 3.5 (line 312) and "Rules for every
card" (lines 45–86). Where the card text differs from either, the card wins.

- `R-ESCALATED` (line 225): once a lane has escalated, no lane yields for drift; a lane stops only before a card
  now out of play or finished.
- D10 (lines 414–417): when a lane escalates the watch stops asking, also when it already asks. From then a pick
  answers yes, except before a card that is now out of play or finished.
- Section 6.2, lines 539–540: `settle()`: from then `pick(subtask_id)` answers `False` only when that card is out of
  play, finished or gone from the tree, and is never sticky; `pick(None)` is `True`.
- Section 6.2, lines 531–536: the unsettled pick (drift, `asked`, `taken`, `BoardError` propagates) is unchanged by
  this card.
- Out of play is `canceled` or `archived`, finished is `done` or `merged`, both in any case: the existing
  `is_out_of_play` and `is_finished` of `unlit/modules/runs/application/logic/card_status.py`. Use them; define no
  new status set.
- Plan rules (lines 45–86), the card's rules and the repository's `CLAUDE.md`: gates green with this card alone; no
  `#` comments; contract-only docstrings, updated on every method whose contract changes; nothing added to
  `tests/fakes/`; tests run real code on the real wired board (`two_stories()`); no sleeps or wall clock; nothing
  stored changes shape (the settled state lives only in the watch object, in memory).

## Behavior

All in `unlit/modules/runs/application/services/plan_watch_service.py`.

### `PlanWatchService.settle(self) -> None` (new)

- Under the watch's lock: the watch becomes *settled*, and `asked` becomes false, also when it was true.
- Reads nothing from the board, raises nothing, does not change `taken`, the measure, the built ids or the still
  remaining ids.
- A second call changes nothing (idempotent).
- Nothing undoes it. `replanned` after `settle` does what it does today (new measure, built, remaining; `asked`
  false) and leaves the watch settled; a run never leaves an escalation, so no method un-settles the watch. If an
  implementation needs an "unsettle", that is the card's stop condition: stop and say so.
- A fresh watch is not settled.

### `PlanWatchService.asked` (contract changed)

True from a pick that answered `False` for drift until the next `replanned` or `settle`; false at construction and
always false once settled (a settled pick never sets it).

### `PlanWatchService.pick(subtask_id)` when settled (new branch; the unsettled path is unchanged)

Under the watch's lock:

1. `subtask_id is None`: answers `True`, reads nothing, takes nothing.
2. Otherwise read the held node's tree once: `board.tree(milestone.id, repo_dir=root)`, the current measure's id. A
   `BoardError` propagates unchanged; `asked` stays false and `taken` stays as it was.
3. Find the node whose `id` is `subtask_id` anywhere in the tree read, the root included (depth first; ids are
   unique on a board).
4. It answers `False` when no node has that id (deleted, or moved out of the milestone), or that node's status is
   out of play (`canceled`, `archived`) or finished (`done`, `merged`), in any case. Such a `False` is not
   remembered: `asked` stays false, nothing is taken, nothing stops being remaining, and the next pick is judged on
   its own.
5. Any other status (`todo`, `in_progress`, `blocked`, an unknown status) answers `True`: `subtask_id` is added to
   `taken` and stops being remaining, exactly as an unsettled `True` does.

What a settled pick never looks at: drift of the pending work (`drifted`), the cards at the wrong depth
(`misplaced`), whether the tree read can be ordered (no flatten, so a `CensusOrderError` never arises from a settled
pick and a cycle among siblings stops nothing), titles, descriptions, `blocked_by`, and the status of the card's
story or milestone. Only the named card's own status and presence count.

### Docstrings

Update the class docstring (the watch can be settled; what a settled pick reads), `asked`, `pick` (both branches)
and `replanned` (it leaves a settled watch settled). Add one for `settle`. Contract only: no milestone, no card
number, no history.

## Tests

All in `tests/modules/runs/application/services/test_plan_watch_service.py`, the existing **service tier** file:
the subject is one service wired on the real board of `two_stories()` (real `unlit` program, real store in the
sandbox), its only faked edges those the suite already fakes. That tier is right because the behavior is the
service's own state machine over a real board read; no lane, supervisor or engine is involved (those are 2.6–2.8).
Reuse the file's helpers `watching`, `held`, `ids`, `with_a3`, `CountedBoard` and the board edits `marked`,
`deleted`, `added`, `retitled`, `blocked_into_a_cycle` from `tests/modules/runs/application/wired.py`. Add no helper
to `tests/fakes/` and no new file.

1. `test_settled_it_asks_no_more_though_the_board_changed`: settle a fresh watch; add `a3` (`with_a3`), retitle a
   card, add an open card below `a1`, and put `a1`/`a2` into a sibling cycle (`blocked_into_a_cycle`). Picks of
   `a1`, `a2`, `b1` and `None` all answer `True`; `asked` is false; `taken` is exactly `a1`, `a2`, `b1`. Each of these
   edits stops an unsettled pick in the file's existing tests, so the test proves the drift check is off.
2. `test_settled_while_it_asked_it_stops_asking`: a drift pick answers `False` and `asked` is true; `settle()`;
   `asked` is false; the next pick of `b1` answers `True` and takes it. A second `settle()` changes nothing: `asked`
   still false, `taken` unchanged, the next pick still `True`. Then `replanned(held(w))` and an edit that is drift
   (`with_a3` again or a new card): the pick still answers `True` — the watch stays settled.
3. `test_settled_it_stops_only_before_a_card_now_canceled_or_done`: parametrized over `canceled`, `archived`,
   `done`, `merged`: settle, mark `b1` with the status, `pick(b1)` is `False`, `b1` not in `taken`. Also in this
   test (or a sibling parametrization): a deleted card (`deleted(w, "b1")`) answers `False`; `in_progress` and
   `todo` on `b1` answer `True` and `b1` is taken, and so does `a2`, which the board reads `blocked` while `a1` is
   open. The board stores statuses only in lower case (`unlit/modules/board/domain/status.py`), so the any-case rule
   is not tested here; `is_finished` and `is_out_of_play` already carry it.
4. `test_settled_a_stopped_pick_does_not_stop_the_next_one`: settle; mark `a1` `canceled`; `pick(a1)` is `False`;
   `asked` is false; `taken` lacks `a1`; the next `pick(a2)` and `pick(b1)` are `True` and both are taken. Mark `a1`
   `todo` again: `pick(a1)` now answers `True` (nothing was remembered about it).
5. `test_settled_a_pick_of_none_reads_nothing_and_a_board_error_propagates` (added by this spec; within the
   card's line estimate): with a `CountedBoard`, settle, `pick(None)` is `True` and `trees == 0`; then
   `deleted(w, "M")` and `pick(b1)` raises `BoardError`, `asked` stays false, `taken` unchanged.

Every assertion is on the watch's answers, `asked` and `taken`; none on time.

## Error paths

- `BoardError` from the read of a settled pick: propagates unchanged, state as before (test 5).
- No other exception is new. `settle` raises nothing.

## Out of scope

- Who calls `settle`: the supervisor on `LaneEscalated` (card 2.8, plan 3.8; design 6.2 lines 560–561).
- The lane asking the watch before each card and turning `False` into a stop (cards 2.6/2.7).
- The replan service and the engine loop (story 4), which end the loop on an escalated outcome.
- Any change to `drifted`, `misplaced`, `card_status.py`, or a file outside the two named. No new stored field,
  event, status, command or option.
- Reading a card's ancestors: a subtask under a canceled story but itself open answers `True` after `settle`. The
  card and D10 name only "that subtask's card"; the resume plans from the board.

## Stop conditions

- `settle` would have to be undone (a run never leaves an escalation).
- The change would pass 300 changed lines (`git diff -M --numstat`): report it. The code and its tests cannot be
  split into two green cards; the split would be tests 1–3 in this card and tests 4–5 in a follow-up.
- An existing test of the file fails, or would need an edited assertion.
