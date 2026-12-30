# 7.1 tests: a card moved between two running milestones — design spec

Card: `dbb91ace-033c-4ab2-8c94-09fc8bf24d1a`, plan card 7.1, plan key `live-board-3/moved-card`.
Kind: behavior. Tests only; no file of `unlit/` changes.

## Goal

Pin, over a real board run of two milestones, that a card moved from one running milestone (the *sender*) to another
running milestone (the *receiver*) is built once, by the receiver, and that no other run can take a card a replan
took.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-CLAIMS`: an accepted replan makes the run's claims those of the new plan and of the cards it took, in one step under its lease; a card another live run holds refuses the plan, naming the card and the run. | design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (branch `docs/live-board-3-spec`), line 222 |
| `R-WAIT`: while the board cannot be planned no new card starts; the board is read again every `BLOCKER_POLL_SECONDS`. | design line 223 |
| D8: the swap `RunRecords.reclaim(token, claims)` moves the claims in one step; keys of cards that left are released, keys of cards that joined are taken. | design lines 395–407 |
| D9: a card another run holds is a refusal like any other; the whole run starts nothing. | design lines 408–413 |
| 6.3 "Two live runs and one card": B's replan is refused (`ClaimedError` from the preflight) and waits; A sees drift at its next pick, plans again without the card, the swap frees it; B's next read takes it. | design lines 678–684 |
| 6.3 "A board run": each milestone run plans again by itself in the one event loop; the board loop takes no part. | design lines 716–723 |
| 6.4: a `--card` run on a card the run plans is refused with `ClaimedError`, also for a card taken in a replan. | design lines 734–739 |
| Plan card 7.1 (two milestones, no edge, `max_concurrent` 2, `moved`, worktrees under the receiver's prefix, runs ordered by events). | plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, lines 1040–1049 |
| Rules of every card (no `#` comments, contract-only docstrings, no wall-clock asserts or sleeps, nothing in `tests/fakes/`, never loosen a guard or an existing test). | plan line 45 onward; `CLAUDE.md`; the card text |

Where the card text and the plan or design differ, the card is right.

## File

- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (integration tier per
  `uv run xarch where`; the board run is wired as `bootstrap/` wires it, only edges faked). Append after the last test
  (line 1096). About 150–200 lines; stop above 400 changed lines.

No other file changes. `tests/fakes/`, `wired.py` and `milestone_program.py` are read and used, not edited.

## The board both tests use

`a_board((1, ()), (2, ()))` of this file: `Milestone 1` (`Story 1`, `Story 1 subtask 1`) and `Milestone 2` (`Story 2`,
`Story 2 subtask 1`), no edge between them. The run is `run_board(w, w.board_runs(replans=...), max_concurrent=2)`, so
both milestone runs are live at once. The board loop's own pause (`board_runs(pause=...)`) is not scripted: no
milestone waits in the board loop, so the default `endless` is right. The sender's run id is
`mint_run_id(milestone(w, 1), NOW)`, the receiver's `mint_run_id(milestone(w, 2), NOW)`.

A small local reader of `run_claims` gives the run that holds a claim key now (or `None`), as
`test_replan_service.py`'s `claims` does at line 1156; the key of a card is `card_claim(card_id)`.

## Test 1 — `test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver`

### Set-up

- Before the run, `Story 1 subtask 2` joins `Story 1`, blocked by `Story 1 subtask 1`, with
  `joined(w, ..., prefix=a_prefix(milestone(w, 2)))`: its worktrees are given to the command runner under the
  **receiver's** prefix, the only prefix it is ever built under. The sender's first plan holds it, so the sender claims
  `card:<Story 1 subtask 2>` from its start; the sender never starts it.
- The move is made from inside the sender's `("Story 1 subtask 1", "implement")` phase, on the lane's thread:
  `moved(w, "Story 1 subtask 2", "Story 2")`, then `rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")` so
  `Story 2` is one chain (the chain rule, `unchained_subtasks`, counts a blocker outside the story for nothing). Both
  changes are made before any read can see the board: the sender's lane is held in this phase, and the receiver's
  lane waits for the event below. Then the effect sets the event `moved` and waits for the event `go` at most
  `HANG_GUARD`, recording whether `go` came.
- The receiver's `("Story 2 subtask 1", "implement")` phase waits for `moved` at most `HANG_GUARD` and records whether
  it came. So the receiver's card in hand ends, and the receiver plans again, only after the move, while the sender
  still holds the moved card's claim.
- The replans are `w.replans(pause)` with a scripted `pause(seconds)`, awaited only by a refused read. On its first
  call it appends `seconds`, records the holder of `card:<Story 1 subtask 2>` and every phase of
  `Story 1 subtask 2` launched so far, sets `go` (the sender's card in hand ends), then awaits
  `asyncio.to_thread(freed.wait, HANG_GUARD)` and records the result, then returns. `freed` is a `threading.Event`
  set by a spy on the program's `w.app.ports.runs.records.reclaim` (put in place with pytest's `monkeypatch`): it calls
  the real swap, then sets `freed` once the moved card's claim is no longer the sender's. Any later call appends its
  `seconds` and returns at once.
- The moved card's `("Story 1 subtask 2", "implement")` phase records the holder of its claim.
- All three phase effects are given in one `playing(w, calls={...})`, after the join, so every title is in `w.ids`.

### Observable behavior to assert

1. The run payload: `ok` is true; `statuses(payload) == [(m1, "done"), (m2, "done")]`.
2. The ordering events all came: `moved` was seen by the receiver, `go` released the sender, `freed` was set.
3. The receiver was refused and waited once: the pause's `seconds == [BLOCKER_POLL_SECONDS]`.
4. The refusal names the card and the sender: the store holds exactly one `board_change_refused` warning text (read
   with `written(w, "warning")` of `milestone_program.py`, filtered on `code`), and it starts with
   `ClaimedError: card <Story 1 subtask 2's id> is being driven by run <sender run id>`.
5. While refused, the receiver started nothing: at the pause's first call no phase of `Story 1 subtask 2` had been
   launched.
6. The claim key named the sender first and the receiver after: the holder recorded at the pause's first call is the
   sender's run id; the holder recorded in the moved card's implement phase is the receiver's run id.
7. Built once, by the receiver: `phases(w).count(("Story 1 subtask 2", "implement")) == 1` and
   `w.statuses()["Story 1 subtask 2"] == "done"`.

## Test 2 — `test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused`

### Set-up

- From inside `Milestone 1`'s `("Story 1 subtask 1", "implement")` phase, two cards join
  `Story 1` as one chain: `Story 1 subtask 2` blocked by `Story 1 subtask 1`, and `Story 1 subtask 3` blocked by
  `Story 1 subtask 2`, with `joined(w, ..., prefix=a_prefix(milestone(w, 1)))` (Milestone 1 is the receiver of both).
  The same effect registers, on the playing agent (`w.fakes.launcher.agent.calls`, keyed by card id and phase), an
  effect for `(<Story 1 subtask 2's id>, "implement")`, since that card was not in `w.ids` when `playing` was called.
- That second effect, on the added card's lane thread, calls the synchronous
  `w.card_runs().run(<Story 1 subtask 3's id>, root=REPO, branch_prefix=<a prefix of its own>, base_branch="main",
  commands=VERIFIED)` and records the `ClaimedError` it raises (or that none was raised).
- The replans are the wired default: no pause is scripted, so a replan that waits fails the test (`unscripted`).

### Observable behavior to assert

1. The card run was refused with `ClaimedError` whose `key == card_claim(<Story 1 subtask 3's id>)` and whose
   `run_id` is Milestone 1's run id: the claim exists only because the replan took the card (the card preflight
   claims `card:<id>` alone, `card_preflight_service.py:97`).
2. The refused card run wrote nothing: the runs the store holds events of are exactly the two milestone runs
   (`sorted(recorded(w))`).
3. The milestone run still built the card once: `statuses(payload) == [(m1, "done"), (m2, "done")]`,
   `phases(w).count(("Story 1 subtask 3", "implement")) == 1` and `w.statuses()["Story 1 subtask 3"] == "done"`.

## Error paths and stop conditions

- If either test fails, that is a defect of an earlier card: stop and report the test and what it shows. Do not edit
  `unlit/` and do not weaken an assertion to make it pass.
- No new field, table, event kind, status, command or option; no edit of `tests/fakes/`, `wired.py`,
  `milestone_program.py`, `tests/architecture/`, `ruff.toml`, `tests/recordings/` or any existing assertion.
- Over 400 changed lines (`git diff -M --numstat`, specs and plans not counted): stop; the split is one test per card.

## Out of scope

- The sender took the moved card before the move (A keeps the claim; B escalates after 30 reads and its resume
  refuses with `stack:`), design line 680: not tested here.
- Two runs that each receive a card of the other and both end `escalated` (design line 691): card 7.2.
- A card moved into a milestone not yet started (the board loop sets the receiver aside, design line 720): not here.
- `--story` runs refused on a replan-taken card, the escalation counts of `R-WAIT` (`BOARD_WAIT_POLLS`,
  `BOARD_WAIT_LIMIT`), pause and cancel during the wait: other cards.
- Any change of `unlit/`.

## Tests list

| Test | Tier | Why this tier |
|---|---|---|
| `test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver` | integration (`tests/modules/runs/application/services/`) | The behavior lives between two milestone runs, the board loop, the replan, the claims store and the real board; only a whole wired board run shows it. |
| `test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused` | integration (same file) | The refusal comes from the card run's preflight reading claims a live replan swapped in a real store; it needs a live milestone run holding its lease. |

## Gates (the verify step runs them)

`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Inside a step run only
`uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py` (or `-k` the two names) and the
two checks.

## Review focus for the planner

1. The receiver's refused read reaching the pause *before* the sender sees drift: ordered by `moved` and `go`; a pause
   called a second time means the claim was still the sender's when the pause returned, which `freed` prevents.
2. `Story 2` must be one chain after the move, or the receiver's refusal is the chain rule, not the claim; assertion 4
   pins the text.
3. The spy on `reclaim` must call the real swap unchanged and only observe; it may be called by either run.
4. A `ClaimedError` raised on a lane thread must be caught in the effect, not let out of the agent's play, or the
   milestone's card would fail instead.
5. The claims reader runs on a lane thread and on the event loop; it opens its own connection
   (`w.app.run_store.connect()`) each call.
