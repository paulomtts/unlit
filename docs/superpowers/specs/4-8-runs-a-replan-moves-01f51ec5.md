# 4.8 runs: a replan moves the run's claims — design spec

Card `01f51ec5`, plan card 4.8 (`Plan-Key: live-board-3/replan-claims`). It comes after 4.7 (`2be524c4`, on this
branch as `f33508a6` and `6ca5f113`), which made a held card one refusal whatever its holder's heartbeat age.

**Goal.** After a replan, the run holds the claims of the cards it will build and of the cards it has built, and no
other claims. So no two runs build one card.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec` (read with
`git show docs/live-board-3-spec:<path>`). Where they differ from the card, the card is right.

- Design requirement `R-CLAIMS`, line 222: "When a replan is accepted the run's claims become those of the new plan
  and of the cards it took, in one step under its lease. A card another live run holds refuses the plan, naming the
  card and the run."
- Design D8, lines 395-406: the swap is `RunRecords.reclaim(token, claims)` (runstore `SwapClaims`), one write
  transaction fenced by the hold's lease; the hold is named by its token, not by the calling context; the replan calls
  it with the new plan's keys and `card:<id>` of every taken card ("a finished card keeps its claim"). Rejected there:
  leaving added cards unclaimed, and releasing the hold to take a new one ("the token would change under the poster,
  the control window and the heartbeat").
- Design D9, lines 408-412: a card another run holds is a refusal like any other; nothing is parked.
- Design D4, lines 360-371: `BLOCKER_POLL_SECONDS` (60 s) between reads, `BOARD_WAIT_POLLS` reads with one text,
  `BOARD_WAIT_LIMIT`; the refused errors, `ClaimedError` and `RecordsRefusedError` among them.
- Design §6.2, lines 563-590: `ReplanService(preflight, board, records, pause, watches, clock)`; step 4 of one read
  is "`records.reclaim(poster.token, <the new keys, then card:<id> of each taken card>)`, through `waited`; a
  `ClaimHeldError` is raised as `ClaimedError`, the clock read once"; a refused read may come from that step, and
  "the watch still asks, so the next read makes every step again".
- Design §6.4, lines 734-739: the run's claims are the milestone card, every story it plans, every remaining subtask,
  every subtask it started, the integrate branch; "keys of cards that left are released, keys of cards that joined
  are taken, a key that stays keeps its row".
- Plan, Rules for every card (from line 45), line 70: the signatures of §6.2 are final; a card adds an argument to
  `ReplanService` where §6.2 has it. `clock` is the last constructor argument.
- Plan card 4.8 (line 637): the behavior, the test names, the stop condition.
- `CLAUDE.md` and `AGENTS.md`: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests
  run real code wired as `bootstrap/` wires it, only edges faked, nothing added to `tests/fakes/`; no test sleeps or
  asserts on the wall clock; temporary files only through `tempfile` or `tmp_path`.

## What exists (read, not changed)

- `RunRecords.reclaim(token, claims)` (`unlit/modules/runs/application/ports/run_records.py:40`, adapter
  `unlit/modules/runs/adapters/runstore_run_records.py:168`, card 1.4): makes the claims of the hold `token` exactly
  the keys given, in one step; token, lease and heartbeat unchanged. Refusals, each with nothing changed:
  `ClaimHeldError(holder)` for the first key, in the order given, that another run's live lease holds;
  `RecordsRefusedError` for a store refusal, a token no open hold has included. `LeaseLostError` crosses unchanged.
- `ClaimedError(holder, now)` (`unlit/modules/runs/domain/errors.py:253`) and `refusal_text`
  (`unlit/modules/runs/application/logic/refusal_text.py`): the text of a `ClaimedError` names the kind, the key's
  name and the holder's run, without pid, host and heartbeat age.
- `card_claim(card_id)` (`unlit/modules/runs/application/logic/claim_keys.py:9`): `card:<card_id>`.
- `MilestonePreflight.keys` of a resume preflight: `milestone_claims` — the milestone card, every planned story,
  every remaining subtask, the integrate branch. A `done` subtask is not among them.
- `PlanWatchService.taken`: every subtask id a pick ever took; a frozenset; it never shrinks.
- `Clock` (`unlit/kernel/time.py:6`), `.now()`.

The stop condition of the card ("the token of the run's lease would change") is not met: `reclaim` keeps the token.

`ReplanService` is not built by `bootstrap/` today (`grep -rn 'ReplanService(' unlit` finds only its own module); the
engine wiring is card 4.9. So the constructor change reaches only the tests.

## Behavior

### Constructor

`ReplanService(preflight, board, records, pause, watches, clock)`, `clock: Clock` last. Construction still reads and
writes nothing.

### One read that the preflight accepts

The order of one read becomes (the first three steps unchanged):

1. `stop.stop_requested()`: when true, the answer is `None`.
2. When `watch.asked` is false: `watch.pick(None)` on a worker thread; `True` answers `pre` itself. Nothing is
   swapped, recorded or written in that case.
3. The resume preflight on a worker thread, as today. Call its answer `new`.
4. **The swap.** One call `records.reclaim(poster.token, keys)` through `waited`, where `keys` is `new.keys` in
   their order, followed by `card_claim(<id>)` of each id of `watch.taken`, in sorted order, each key once (a key
   already listed keeps its first place). `watch.taken` is read after the preflight answered.
5. The `board_replan` notice through `waited`, then `watch.replanned(...)`, then the answer — as today, except that
   the answer's `keys` are the `keys` of step 4, not `new.keys`.

Placement: today `replan` calls `_adopt` in the `else` of its `try`, outside the `except _REFUSED`. The swap and the
`ClaimHeldError` to `ClaimedError` conversion must run where the refusal is caught (for example inside `_reread`, after
the preflight, or in the `try`), so a refused swap goes the way of a refused preflight. `_adopt` takes the swapped keys.
`ClaimHeldError` is not in `_REFUSED`; only its conversion is.

Observable consequences, over the real store:

- A key of a card that left the plan (not in `new.keys`, not taken) is no longer this run's claim: the `run_claims`
  row is gone.
- A key of a card that joined is this run's claim, under the run's lease token.
- A key that stayed keeps its row: same `run_id`, same `token`, same `claimed_at`.
- A taken card that is now `done` (so not in `new.keys`) keeps its claim and is in the answer's `keys`.
- The token of the run's lease, its row and its heartbeat are unchanged by the replan.
- There is no moment at which the run holds no claim: the swap is one `reclaim` call, which is one transaction.

### The swap refused

- **Another run holds a key** (`ClaimHeldError`, raised by `reclaim` when another run took a key between the
  preflight and the swap): it is raised as `ClaimedError(error.holder, clock.now())`, the clock read once, and that
  read is a refused read like any other (D4, D9): its text is `refusal_text` of that `ClaimedError`; it is told once
  (the `board_change_refused` notice and the milestone card's comment), counted toward `BOARD_WAIT_POLLS` and
  `BOARD_WAIT_LIMIT`, then `pause(BLOCKER_POLL_SECONDS)`, then the next read makes every step again.
  In this case: no claim changed (reclaim changes nothing on a refusal), no `board_replan` notice is recorded,
  `watch.replanned` is not called, `watch.asked` stays true. The text equals the text the preflight itself would give
  for the same holder, so a holder the next preflight sees counts in one run of reads with it.
- **The store refuses** (`RecordsRefusedError`, a busy store or a token no open hold has): a refused read with
  `refusal_text` of that error, with the same consequences. This falls out of `RecordsRefusedError` already being a
  refused error; no new branch.
- **`LeaseLostError`** and any other exception of `reclaim` propagate unchanged and end the call, with no notice
  recorded and `watch.replanned` not called.
- `asyncio.CancelledError` is never caught; `waited` finishes the swap before a cancellation propagates.

### Docstrings

- The class docstring: its writes now include the one claim swap of each replan that plans again, made through
  `waited` and `records`.
- `replan`: state step 4 (the swap, its keys and their order, before the notice), that the answer's `keys` are the
  swapped keys, that a `ClaimHeldError` of the swap is a refused read as a `ClaimedError` of its holder at
  `clock.now()`, that a refused swap changes no claim, records no notice and leaves `watch` asked, and add `reclaim`
  (`LeaseLostError`) to the list of calls whose other exceptions propagate. Contract only: no history, no milestone.
- `Wired.replans`: "... the real watch and the fake clock".

## Test-side change the swap forces (read this before planning)

`tests/modules/runs/application/services/test_replan_service.py` builds its poster with `poster_of(w, pre)`, whose
token is the constant `TOKEN = "the-replan-lease-token"`, not the token of the hold the recorded stage
(`w.engine().recorded(pre)`) takes. Once the replan swaps under `poster.token`, every existing test whose replan is
accepted would get `RecordsRefusedError` (no open hold has that token), loop into `unscripted(w)` and fail. In the
real engine (card 4.9) the poster carries the hold's token, so the tests must too.

Constraints on the fix:

- No existing assertion is edited (CLAUDE.md, card Rules). Only helper bodies and defaults change: `poster_of`,
  `replan_of`, `replanned`, `refused_body`, `TOKEN`, and the three direct `ReplanService(...)` calls at lines 208,
  333 and 455, which get `w.fakes.clock` as the sixth argument.
- The poster a replan test uses while the run is held carries that hold's token. The token is available as
  `RecordedMilestoneRun.token` (yielded by `recorded`) and, while the hold is open, in the store's `run_leases` row of
  `pre.run_id`. The `run_leases` row is deleted when the hold is released.
- `refused_body(w, pre, detail)` must build the body with the token the poster used, because the comment key holds
  it. It is called in assertions after the hold was released (lines 781, 811, 992, 1013, 1078, 1116), so it cannot
  read `run_leases` then.

Recommended mechanism (the planner may choose another one that meets the constraints and loosens nothing):
`replanned` takes the token from `with w.engine().recorded(pre) as run`; `replan_of` builds its default poster with
the token of the open `run_leases` row of `pre.run_id` (falling back to `TOKEN` when none is open); every token a
default poster is built with is remembered per `(data_dir, run_id)` in a small module-level mapping that
`refused_body` reads, falling back to `TOKEN`. Do not derive the token in `refused_body` from the posted comment's
own key: that makes the key check tautological, which loosens the existing assertions.

If an existing test still fails after the helper change, stop and report it; do not edit its assertion.

## Tests

All four are in `tests/modules/runs/application/services/test_replan_service.py`, the service tier of `runs`:
they drive `ReplanService` wired as `bootstrap/` wires it (through `w.replans(...)` or the file's `reading`-style
helper) over the real board, the real `runstore` and real `git` in the sandbox repository, with only the clock and
the pause faked. That tier, not a whole-run test, because the behavior is one call of one service and its effect on
the store; the whole-run path is card 4.9's.

Reading claims: add one helper in the test file, e.g. `claims(w) -> dict[str, tuple[str, str, str]]`, the
`run_claims` rows of the store as `key -> (run_id, token, claimed_at)`, read through `w.app.run_store.connect()` (as
`held_by_other` and `a_lease_row` write rows). To see that a staying row was not rewritten, advance `w.fakes.clock`
(e.g. 60 s) after the recorded stage and before the replan, so a re-inserted row would carry another `claimed_at`.

1. `test_the_claims_are_those_of_the_new_plan` — run held by the recorded stage; a change where one card leaves and
   one joins (e.g. `a2` canceled and `a3`-style card added, or `four_changes`); replan.
   Assert: the left card's key has no row; the joined card's key is this run's (the run id, the hold's token); a key
   that stayed (e.g. `card:<M>`, `card:<a1>`) has the same row as before the replan; the answer's `keys` equal the
   set of this run's keys in the store; the lease token is the one the hold yielded.
2. `test_a_card_the_run_took_keeps_its_claim_when_it_is_finished` — the watch takes `a1` with `watch.pick`, then `a1`
   is marked `done` (with its branch, `finished`) and the board drifts so the watch asks; replan.
   Assert: `card:<a1>` is not in the new preflight's own keys (`resume_of(...).keys` or `remaining_ids`), yet it is in
   the answer's `keys` and its row is this run's, unchanged.
3. `test_a_claim_lost_between_the_preflight_and_the_swap_refuses_and_changes_no_claim` — wrap the preflight's real
   call with `monkeypatch` so that right after the real preflight answered it writes another run's live lease and its
   claim of a key the new plan needs (`held_by_other`-style rows: `OTHER`'s lease via `a_lease_row`, its
   `run_claims` row of the card that joined — a key this run does not hold yet, because `run_claims` has one row per
   key and an injected row of a key the run holds would replace the run's own row). Script the first pause to snapshot `claims(w)`, the `board_replan`
   notices and `watch.asked`, then request the stop, so the replan answers `None`.
   Assert: the snapshot's claims are the claims before the replan plus only `OTHER`'s injected row (this run's rows
   unchanged); no `board_replan` notice; `watch.asked` is true; one `board_change_refused` notice whose text is
   `refusal_text(ClaimedError(<OTHER's holder>, <now>))` (starts with `ClaimedError: `, names the card and `OTHER`,
   no pid, host or age); `pauses.seconds == [60.0]`; the answer is `None`.
4. `test_a_held_card_freed_after_two_reads_is_then_claimed_and_planned` — another live run holds a card the new plan
   needs (`held_by_other` holds `a1`; plus a change so the replan has something to plan, e.g. `with_a3`); the second
   pause deletes `OTHER`'s claim and lease rows.
   Assert: `pauses.seconds == [60.0, 60.0]`; the answer is a `MilestonePreflight` whose `keys` contain `card:<a1>`;
   the `run_claims` row of `card:<a1>` is this run's (run id and the hold's token); one `board_replan` notice.

Existing tests: all keep passing unchanged in their assertions, with the helper change above.

## Size

About 230 counted lines (card estimate): service about 30, `wired.py` about 3, the helper change about 25, the four
tests and the `claims` helper about 170. The card stops at 400 changed lines (`git diff -M --numstat`, specs and plans
not counted); between 300 and 400 the report names the count.

## Out of scope

- Any change of `RunRecords`, the runstore, `SwapClaims` or the store's tables (card 1.4 built them).
- `prepare(new)` under the board's write lock (§6.2 step 5) and `BoardLockError` as a refused error: later cards of
  story 4.
- Wiring `ReplanService` into `MilestoneEngineService` and `bootstrap/`, and the engine planning again between cards:
  card 4.9.
- A `--card` or `--story` run refused for a card taken in a replan (§6.4, last sentence): it follows from the claims
  this card writes; no test of it here.
- Files the card forbids: `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`,
  `milestone_preflight_service.py` (card 3.2 only), and the other application files the card lists.
- No new field, table, column, migration, event kind, run status, command, option or exit code; no change of
  `pyproject.toml` or `uv.lock`; nothing added to `tests/fakes/`.

## Stop conditions

- The token of the run's lease would change (it does not: `reclaim` keeps it).
- An existing test fails for a reason other than the missing clock argument or the fake poster token, or its fix
  would need an assertion edited.
- More than 400 changed lines.
