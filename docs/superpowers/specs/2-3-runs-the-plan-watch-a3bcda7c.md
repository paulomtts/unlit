# 2.3 runs: the plan watch — design spec

Card `a3bcda7c`, plan key `live-board-3/watch-drift`, plan card 3.3 (this milestone's 2.3). Kind: behavior.
About 270 counted lines, code and tests together, in two new files. Blocked by card 2.2 (`e69b2480`, done).

## Goal

One service per run answers, right before a card starts, whether the board still gives the plan in force. When it
does not, the service says "no" and asks for a replan, and keeps saying "no" until the run tells it the new plan.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`
(read with `git show docs/live-board-3-spec:<path>`). Line numbers are of that file. Plan:
`docs/superpowers/plans/2026-12-28-live-board-3.md` on the same branch, card 3.3 and "Rules for every card"
(lines 45–75). Where the card text differs from either, the card wins.

- Section 4, lines 306–311 (*Taken*, *Settled*): taken is every subtask this process started, ever; a settled card
  is never compared; a taken card the new plan holds as remaining is not settled until its lane picks it again;
  cards the plan reads finished and the board does not are settled.
- Section 4, lines 312–316 (*Pending work*, *Drift*): drift is a difference in pending work between the board read
  now and the board as it was read for the plan in force. `drifted` (card 2.1,
  `unlit/modules/runs/application/logic/pending_work.py:30`) already computes it and already widens `settled` by
  every subtask finished in both boards.
- Section 4, lines 322–327: no write of the run is drift. The service relies on that by keeping the run's own
  cards settled (taken and `built`); it does not filter writes itself.
- Section 6.2, lines 527–542: `PlanWatchService(board, root, milestone, built=())`, one per run, one lock around its
  state and its read; `pick`, `asked`, `taken`, `replanned`; it compares the board with the board, never with the
  plan's census (line 542).
- Section 6.2, line 565: a service may not build another service. This service builds none and holds no run
  records; the card's stop condition is not met.
- Requirements `R-ADD` (line 209), `R-CANCEL` (line 210), `R-ORDER` (line 211): an added card, a canceled card and a
  reordered board each change pending work, so each is drift at the next pick. Acting on the drift (the replan) is
  card 4.x work, not this card's.
- Plan rules (lines 47–75) and the repository's `CLAUDE.md`: gates green with this card alone; no `#` comments;
  contract-only docstrings; every new public name reached by a test (`dead-code.untested`); no method that only
  forwards (`pass-through`); no `_name` imported across modules; tests run real code wired by `bootstrap/`, nothing
  added to `tests/fakes/`; no sleeps and no wall clock in tests; no stored shape changes.

### Where this card deliberately narrows design 6.2

Design 6.2 (lines 534–540) also has the pick compare `misplaced` of the two trees, answer `False` on a
`CensusOrderError`, and offer `settle()`. Per the card these belong to sibling cards: cards at the wrong depth and a
cycle to 2.4, `settle` to 2.5. In this card a `CensusOrderError` raised by `flatten_milestone` is not caught: it
propagates from `pick`, with the state left as it was (see *Error paths*). Card 2.4 changes that.

## Inputs (existing, not changed)

- `RunsBoard.tree(card_id, *, repo_dir)` → `CardNode`, `unlit/modules/runs/application/ports/runs_board.py:22`;
  an unknown id is a `BoardError`; every read is fresh (nothing cached).
- `CardNode`, `unlit/modules/runs/domain/published.py:56`.
- `flatten_milestone(root)` → `Census`, `unlit/modules/runs/application/logic/flatten_milestone.py:9`: drops
  out-of-play cards at every depth; raises `CensusOrderError` on a cycle.
- `drifted(before, after, settled)` → `bool`, `unlit/modules/runs/application/logic/pending_work.py:30`.
- `BoardError`, `CensusOrderError`, `unlit/modules/runs/domain/errors.py`.

## Behavior

New file `unlit/modules/runs/application/services/plan_watch_service.py` (part `application/services/` of `runs`,
integration tier; may import the module's `logic`, `domain`, `ports`, and the standard library's `threading`). Run
`uv run xarch where <path>` before creating each file.

### `PlanWatchService(board: RunsBoard, root: Path, milestone: CardNode, built: Collection[str] = ())`

- `milestone` is the node of the board's tree the plan was made from, exactly as the board gave it (the held node).
  `built` holds the ids of the cards the plan reads finished and the board does not.
- Construction reads nothing from the board and raises nothing for any arguments of these types.
- Starts with `asked` false and `taken` empty; nothing is remaining.
- Safe to call from several threads: one lock is held around every read and write of its state and around the board
  read inside `pick`, so two picks never interleave and `taken` never loses an id.

### State a caller can observe

- `asked` (property, `bool`): true from a pick that answered `False` until the next `replanned`.
- `taken` (property, `frozenset[str]`): every subtask id a pick ever took, since construction; never shrinks, not
  even at `replanned`. A new frozenset each read; changing nothing.

### `pick(self, subtask_id: str | None) -> bool`

1. When `asked` is true: answers `False`. The board is not read; nothing changes.
2. Otherwise it reads `board.tree(<held node>.id, repo_dir=root)` once and answers whether the board drifted:
   `drifted(flatten_milestone(<held node>), flatten_milestone(<node read>), <settled>)`, where
   `<settled>` = (`taken` less the *still remaining* ids) ∪ `built`, and the *still remaining* ids are those named
   `remaining` at the last `replanned` that no pick has named since.
3. No drift: when `subtask_id` is not `None` it is added to `taken` and, if it was still remaining, stops being so
   (it is settled again from now on). Answers `True`. `pick(None)` takes nothing and settles nothing.
4. Drift: answers `False`; `asked` becomes true; `subtask_id` is not taken; the held node does not change.

The held node is never replaced by a node read in `pick`: only `replanned` changes the measure. So a change the
watch did not stop for (a settled card's status) stays invisible, and a change undone before the next pick is
not drift.

Consequences a caller can rely on (all through `drifted`):

- A subtask or a story added under the milestone since the held node, in any status but out of play, is drift —
  also when the added subtask is already `done` (R-ADD).
- A card of the held node canceled or archived since, when not settled, is drift (R-CANCEL); so is a changed
  `blocked_by` or order among unsettled cards (R-ORDER).
- A status written on a settled card (taken and not still remaining, or in `built`) is not drift: this is how the
  run's own marks on cards it built pass.
- A subtask moving between `todo`, `blocked` and `in_progress` is not drift; becoming finished is, unless settled.
- Titles, descriptions, story and milestone statuses are never compared.

### `replanned(self, milestone: CardNode, built: Collection[str] = (), remaining: Collection[str] = ()) -> None`

- From now on `milestone` is the held node and `built` the built cards; the previous ones are dropped (not merged).
- The still remaining ids become exactly `remaining` (the ids the new plan will build); earlier remaining ids are
  dropped.
- `asked` becomes false. `taken` stays as it was. Reads nothing from the board.
- Why `remaining`: a built card set back to `todo` can be planned again; it was taken, but until its lane picks it
  again an edit of it, a cancel among them, must be seen.

### Error paths

- A `BoardError` from `board.tree` propagates from `pick` unchanged (same object). `asked` and `taken` are left as
  they were, and the watch is usable afterwards.
- A `CensusOrderError` from `flatten_milestone` propagates the same way (narrowed scope; card 2.4 changes it).
- `replanned` and the properties raise nothing.

### Docstrings

Class, `pick`, `asked`, `taken` and `replanned` each state the contract above: what is compared, what settles a
card, stickiness, that `taken` never shrinks, the thread safety, and what propagates. No history, no milestone
names, no implementation notes.

## Tests

New file `tests/modules/runs/application/services/test_plan_watch_service.py`. Tier: **integration**
(`application/services/`), because the service's whole job is reading the real board through the `RunsBoard`
port wired by `bootstrap/`; a fake board would test the fake. Each test builds a real board with `wired`, reads
the held node through `w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)` (the pattern of
`test_story_census_service.py:65`), constructs `PlanWatchService(w.app.ports.runs.board, REPO, node, ...)`, and
changes the board between picks only with `added`, `marked` (`tests/modules/runs/application/wired.py:432, 441`).
Board builders: `a_story`, `a_board`, `two_stories` of `tests/modules/runs/application/services/milestone_program.py`
(milestone `M`; `two_stories` is `A` with `a1` then `a2`, and `B` with `b1`). `added` answers the new ids and leaves
`w.ids` as it is; use its answer to name an added card.

| Test | Setup and action | Expected |
|---|---|---|
| `test_an_unchanged_board_lets_every_card_start` | `two_stories`; pick `a1`, `a2`, `b1`, then `None` | every pick `True`; `taken == {a1, a2, b1}`; `asked` false |
| `test_a_card_added_since_stops_the_next_pick` | pick `a1`; `added` a subtask `a3` under `A` (blocked by `a2`) | pick `a2` is `False`; `asked` true; `taken == {a1}` |
| `test_a_card_added_and_already_finished_stops_the_next_pick` | as above with `a3` seeded `status="done"` | pick `a2` is `False`; `asked` true |
| `test_once_one_pick_stopped_every_pick_stops_until_replanned` | add a card; pick `a1` → `False`; then mark the added card `canceled` (board equal to the held one again); pick `b1`, pick `None` | both `False`; `asked` true; `taken` empty; the board was not read after the first `False` (a delegating `RunsBoard` in the test file counts `tree` calls: one read in total) |
| `test_after_replanned_the_new_board_is_the_measure` | add a card; pick → `False`; `replanned(<tree read now>)`; pick `a1`; then mark `b1` `canceled`; pick `a2` | `asked` false after `replanned`; pick `a1` `True`; pick `a2` `False` (a change against the new measure stops again) |
| `test_a_pick_that_names_no_card_takes_none` | pick `None`; then mark `a1` `done`; pick `a2` | first `True`, `taken` empty; second `False` (`a1` was not settled by the `None` pick) |
| `test_a_mark_written_on_a_built_card_stops_nothing` | watch built with `built={a1}` while `a1` is `todo`; mark `a1` `done`; pick `a2` | `True`; `asked` false |
| `test_a_taken_card_planned_again_and_canceled_stops_its_pick` | pick `a1`; mark `a1` `done` then `todo`; `replanned(<tree now>, remaining={a1})`; mark `a1` `canceled`; pick `a1` | `False`; `asked` true; `a1 in taken` |
| `test_a_card_planned_again_is_settled_once_it_is_picked` | pick `a1`; mark `a1` `done` then `todo`; `replanned(<tree now>, remaining={a1})`; pick `a1` → `True`; mark `a1` `done`; pick `a2` | both `True` (once picked, `a1` is settled again and its mark is no drift) |
| `test_a_board_that_cannot_be_read_raises_and_leaves_the_watch_as_it_was` | one watch whose held node is a `CardNode` with an id not on the board (`CardNode(id="nope", title="M", status="todo")`): pick `a1` | `pick` raises `BoardError`; `asked` false and `taken` empty afterwards |

The last test is not in the card's list; it pins the card's own sentence "A `BoardError` propagates" and the
state left unchanged. Drop it first if the change nears 300 lines.

The delegating board in the stickiness test is a small class in the test file that forwards `tree` to the real
port and counts calls; it fakes nothing and is not added to `tests/fakes/`. Thread safety is stated, not tested by
racing threads (no test may wait on timing).

No test touches the machine's `unlit` data folder, sleeps, or reads the clock.

## Out of scope

- What must not stop a pick, a cycle (`CensusOrderError` → `False`), cards at the wrong depth (`misplaced`):
  card 2.4.
- `settle()` and the non-sticky picks after it: card 2.5.
- Any caller: the lane, the supervisor, `ReplanService`, the engine, `bootstrap/` wiring (cards 4.x).
- Any change to `pending_work.py`, `flatten_milestone.py`, the port, or the domain; any stored shape, notice,
  command or option.

## Stop conditions

Stop and say so if the service would have to build another service or hold the run's records, or if the change
passes 300 changed lines (`git diff -M --numstat`); the split would be the service with the first five tests, then
the `replanned`/`remaining` tests in a second card.

## Review focus (for the planner)

1. A `BoardError` mid-pick must leave `asked` and `taken` unchanged and the watch usable (pinned by the last test).
2. `replanned` replaces `built` and `remaining`, never merges them with the old ones; a test should replan with a
   different `built` and see the old one no longer settle (fold into the replanned test if lines allow).
3. A remaining id that a pick names while the board drifted is not taken and stays remaining.
4. `taken` read while another thread picks never raises and never shows a half update (lock around the read too).
5. A `subtask_id` that is not on the board (or is a story id) is just taken on no drift; the service does not check it.
