# 7.2 tests: two milestones that hold each other up both end — design spec

Card: `8de78174-bffe-444c-9dc3-f91ee0490ce7`, plan card 7.2, plan key `live-board-3/mutual-wait`.
Kind: behavior. Tests only; no file of `unlit/` changes. After card 7.1 (`dbb91ace`).

## Goal

Pin, over a real board run, that two milestone runs that wait on each other cannot wait for ever: each gives up after
`BOARD_WAIT_POLLS` (30) refused reads, ends `escalated` with the refusal as its detail, builds nothing it was refused,
and the board run returns its report.

## Inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the branch `docs/live-board-3-spec`.

| Constraint | Source |
|---|---|
| `R-CLAIMS`: a card another live run holds refuses the plan, naming the card and the run. | design line 222 |
| `R-WAIT`: while the board cannot be planned no new card starts; the refusal is commented once per distinct refusal; the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with the same refusal the run ends `escalated`. | design line 223 |
| D4: 60 s between reads, 30 reads with one refusal text; `ClaimedError` and `StoryBlockedError` are refused reads; two refusals are the same when `refusal_text` gives the same text. | design lines 360–379 |
| Section 4: pending work includes each story's `blocked_by`; a change of it is drift, seen at a pick (a lane before a subtask, the engine before Integrate). | design lines 303–328 |
| D9: a card another run holds is a refusal like any other; the run starts nothing; after 30 reads it ends `escalated`; the run does not need to know whether the holder waits on it. | design lines 408–413 |
| 6.3 "Two runs that each receive a card of the other": a refused read swaps nothing, so both keep the card the other needs and both end `escalated`; the run that ends frees its cards. | design lines 692–693 |
| 6.3 "A board run": a milestone that ends `escalated` after the wait is an `escalated` entry, and its dependents are `blocked`; the board loop takes no part in a replan. | design lines 716–723 |
| Plan card 7.2 (both test names, the scripted pause that returns at once after a turn of the loop, hold both runs live with an event, stop if the first test needs the runs to know about each other). | plan, section `### Card 7.2:` |
| Rules of every card (no `#` comments, contract-only docstrings, no sleeps or wall-clock asserts, nothing added to `tests/fakes/`, never loosen a guard or an existing test, edit no existing assertion). | plan `## Rules for every card`; `CLAUDE.md`; the card text |

Where the card text and the plan or design differ, the card is right.

## File

- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (integration tier: a whole board run
  wired as `bootstrap/` wires it, only edges faked). Append after the last test (line 1205). About 190 lines; above
  300 name the count, above 400 changed lines (`git diff -M --numstat`, specs and plans not counted) stop.

New imports this file may need: `BOARD_WAIT_POLLS` from `unlit.modules.runs.application.services.replan_service`.
`tests/fakes/`, `wired.py` and `milestone_program.py` are used, not edited.

## The scripted replan pause both tests use

`w.replans(pause)` with `async def pause(seconds)`: it appends `seconds` to a list and returns after
`await asyncio.sleep(0)` (one turn of the loop; this is not a wait on time). The board loop's own pause
(`board_runs(pause=...)`) is not scripted in either test: the default `endless` wakes the loop when a milestone run
ends, which is all both tests need. A run's `PlanRefused` comes at the 30th refused read with no pause after it, so
each giving-up run calls the scripted pause `BOARD_WAIT_POLLS - 1` times.

If both tests use the same pause, it is one small local helper (the `no-duplicates` guard counts four equal statements
in two places).

## Test 1 — `test_two_milestones_that_swap_a_card_both_end_escalated_and_build_neither_twice`

### Set-up

- `a_board((1, ()), (2, ()))`: two milestones with no edge between them; `run_board(w,
  w.board_runs(replans=w.replans(pause)), max_concurrent=2)`, so both milestone runs are live at once. Run ids:
  `r1 = mint_run_id(m1, NOW)`, `r2 = mint_run_id(m2, NOW)`.
- Before the run, a second subtask joins each story, chained after the first:
  `joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m1))`
  and the same for `Story 2` under `a_prefix(m2)`. Each run's first plan holds its own second subtask, so `r1` claims
  `card:<Story 1 subtask 2>` and `r2` claims `card:<Story 2 subtask 2>` from their starts.
- The swap is made from inside the two cards in hand, one card at a time (the board commands change the working
  directory while they run):
  - `("Story 1 subtask 1", "implement")` on `r1`'s lane: `moved(w, "Story 1 subtask 2", "Story 2")`,
    `rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")`; sets the event `first`; then waits for `second` at most
    `HANG_GUARD` and records whether it came.
  - `("Story 2 subtask 1", "implement")` on `r2`'s lane: waits for `first` at most `HANG_GUARD` and records whether it
    came; then `moved(w, "Story 2 subtask 2", "Story 1")`, `rechained(w, "Story 2 subtask 2", "Story 1 subtask 1")`;
    sets `second`.
  So neither card in hand ends, and neither run reads the board again, before both moves are made. Each story is then
  one chain (the chain rule cannot be the refusal), and each run's next plan holds the card the other run claims.
- Both runs must stay live until both have given up: when one run ends, its lease is released and its claims no
  longer count, so the other's next read would be accepted. The hold is a spy on the program's
  `w.app.ports.runs.records.live_claim` (pytest's `monkeypatch`, as 7.1 spies on `reclaim`): it calls the real
  method and returns its result unchanged; when the result is not `None` and `excluding` is `r1` or `r2` (the replan
  preflight passes the run's own id, `milestone_preflight_service.py:169`), it counts that run's refused claim check;
  at that run's `BOARD_WAIT_POLLS`-th one it sets that run's event and waits, at most `HANG_GUARD`, for the other
  run's event, recording whether it came. The spy runs on a worker thread of the read, so the event loop stays free
  while it waits. Neither run's 30th read is answered until both 30th reads have found the other's claim, so the
  order is the test's, not the machine's.
- All phase effects are given in one `playing(w, calls={...})` after the joins, so every title is in `w.ids`.

### Observable behavior to assert

1. The board run returns: `payload["ok"]` is false; `statuses(payload) == [(m1, "escalated"), (m2, "escalated")]`.
2. Each entry's `detail` names the card and the other run:
   - `r1`'s: ``ClaimedError: card <Story 2 subtask 2's id> is being driven by run <r2>; wait for it, or `unlit pause <r2>` ``
   - `r2`'s: ``ClaimedError: card <Story 1 subtask 2's id> is being driven by run <r1>; wait for it, or `unlit pause <r1>` ``
3. Every ordering event came: `first`, `second`, and both runs' give-up events, each wait answered `True`.
4. Each run waited 29 times between its 30 reads: the pause's list is `[BLOCKER_POLL_SECONDS] * 2 * (BOARD_WAIT_POLLS - 1)`.
5. Each refusal was commented once: the `board_change_refused` warnings (`written(w, "warning")` filtered on `code`)
   are exactly the two texts of assertion 2, in any order (compare sorted).
6. Neither moved card was built, let alone twice: `phases(w).count((title, "implement")) == 0` for
   `Story 1 subtask 2` and `Story 2 subtask 2`, and no title appears twice among the `implement` phases of `phases(w)`.

### Stop condition of this test

If the deadlock can only be shown by letting one run know the other waits on it (any change of `unlit/`, or a hook
beyond the observing spy), stop and say so. It should not: the `ClaimedError` comes from the claims in the store, which
both runs share.

## Test 2 — `test_two_milestones_that_wait_on_each_other_both_end_and_the_board_run_returns`

### Set-up

- `a_board((1, ()), (2, (1,)))`: `Milestone 2` is blocked by `Milestone 1` on the board; `run_board(w,
  w.board_runs(replans=w.replans(pause)))`.
- From inside `("Story 1 subtask 1", "implement")`: `rechained(w, "Story 1", "Story 2")`. A story of milestone 1 is
  now blocked by a card of milestone 2, open and outside the milestone. That changes the story's `blocked_by`, which
  is drift at the engine's pick before Integrate; the replan preflight refuses with `StoryBlockedError`
  (`outside_blockers.py`).

### Observable behavior to assert

1. The board run returns: `payload["ok"]` is false; `statuses(payload) == [(m1, "escalated"), (m2, "blocked")]`.
2. Milestone 1 read the board 30 times: the pause's list is `[BLOCKER_POLL_SECONDS] * (BOARD_WAIT_POLLS - 1)`, and its
   entry's `detail` starts with `StoryBlockedError: `.
3. Milestone 2's entry is `{"milestone_id": m2, "status": "blocked", "blocked_by": [m1]}`.
4. Milestone 2 never started: `recorded(w) == [mint_run_id(m1, NOW)]`.

## Error paths and stop conditions

- If either test fails, that is a defect of an earlier card: stop and report the test and what it shows. Do not edit
  `unlit/` and do not weaken an assertion to make it pass.
- No new field, table, event kind, status, command or option; no edit of `tests/fakes/`, `wired.py`,
  `milestone_program.py`, `tests/architecture/`, `ruff.toml`, `tests/recordings/` or any existing assertion.
- No sleep, no wall clock: every wait is a `threading.Event` waited at most `HANG_GUARD`, its result asserted.
- Over 400 changed lines: stop; the split is one test per card.

## Out of scope

- A card moved from one running milestone to the other and built once (card 7.1, design lines 678–684).
- The sender took the moved card before the move (B escalates, its resume refuses with `stack:`, design line 680).
- A card moved into a milestone not started (the board loop sets the receiver aside, design line 720).
- `BOARD_WAIT_LIMIT` (240 refused reads with changing texts), the count restarting on a changed text, pause and
  cancel during the wait, the resume of an escalated run: other cards.
- Any change of `unlit/`.

## Tests list

| Test | Tier | Why this tier |
|---|---|---|
| `test_two_milestones_that_swap_a_card_both_end_escalated_and_build_neither_twice` | integration (`tests/modules/runs/application/services/`) | The deadlock lives between two live milestone runs, their claims in one real store, the replan and the board loop; only a whole wired board run shows that both end and the board run returns. |
| `test_two_milestones_that_wait_on_each_other_both_end_and_the_board_run_returns` | integration (same file) | The wait is between a milestone run's replan and the board loop's edge between milestones; it needs the board loop's real dependency handling to show the dependent `blocked` and never started. |

## Gates (the verify step runs them)

`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Inside a step run only
`uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py` (or `-k` the two names) and the
two checks.

## Review focus for the planner

1. One run ending before the other's 30th read: its claims are freed and the other's read is accepted, building a
   moved card. The `live_claim` spy prevents it; assertion 6 catches it.
2. A run that reads the board between the two moves plans without its moved-out card and frees it: the `first` /
   `second` events keep both cards in hand until both moves are made.
3. The spy must be on the same `records` object the replan preflight holds (as 7.1's `reclaim` spy is), must only
   observe, and must count only calls with `excluding` one of the two run ids (the board loop's checks pass `None`).
4. A chain left broken after a move makes the refusal the chain rule, not the claim: the `rechained` calls and
   assertion 2's exact texts pin it.
5. Test 2 must not script the board loop's pause: milestone 2 is set aside as `blocked` only after milestone 1 ends,
   and `endless` wakes the loop then.
