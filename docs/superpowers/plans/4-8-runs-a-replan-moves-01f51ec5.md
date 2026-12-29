# 4.8 runs: a replan moves the run's claims — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** after a replan that plans again, the run holds exactly the claims of the cards the new plan will build and of
the cards it took, swapped in one `records.reclaim` call under the run's lease, so no two runs build one card.

**Architecture:** `ReplanService` gains `clock: Clock` as its last constructor argument. One read that the resume
preflight accepts now swaps the claims (`records.reclaim(poster.token, keys)` through `waited`) before the
`board_replan` notice; a `ClaimHeldError` of the swap is raised as `ClaimedError(holder, clock.now())` inside the
`try` whose `except _REFUSED` already turns refusals into refused reads, so a refused swap is waited for like a refused
preflight. The test file's poster helper learns the token of the run's open lease, so its posters carry the hold's
token as the engine's poster will.

**Tech Stack:** Python 3.13, asyncio, pytest (`pytest-xdist`), SQLite run store in the sandbox, real `git`, `uv`,
`ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-8-runs-a-replan-moves-01f51ec5.md`, copied in full in the next section. It binds
the milestone design and plan on the branch `docs/live-board-3-spec`
(`git show docs/live-board-3-spec:docs/superpowers/specs/2026-12-28-live-board-3-design.md`, and
`.../plans/2026-12-28-live-board-3.md`); where they differ from the card, the card is right.

---

## The spec (copied from `docs/superpowers/specs/4-8-runs-a-replan-moves-01f51ec5.md`)

## 4.8 runs: a replan moves the run's claims — design spec

Card `01f51ec5`, plan card 4.8 (`Plan-Key: live-board-3/replan-claims`). It comes after 4.7 (`2be524c4`, on this
branch as `f33508a6` and `6ca5f113`), which made a held card one refusal whatever its holder's heartbeat age.

**Goal.** After a replan, the run holds the claims of the cards it will build and of the cards it has built, and no
other claims. So no two runs build one card.

### Sources and inherited constraints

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

### What exists (read, not changed)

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

### Behavior

#### Constructor

`ReplanService(preflight, board, records, pause, watches, clock)`, `clock: Clock` last. Construction still reads and
writes nothing.

#### One read that the preflight accepts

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

#### The swap refused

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

#### Docstrings

- The class docstring: its writes now include the one claim swap of each replan that plans again, made through
  `waited` and `records`.
- `replan`: state step 4 (the swap, its keys and their order, before the notice), that the answer's `keys` are the
  swapped keys, that a `ClaimHeldError` of the swap is a refused read as a `ClaimedError` of its holder at
  `clock.now()`, that a refused swap changes no claim, records no notice and leaves `watch` asked, and add `reclaim`
  (`LeaseLostError`) to the list of calls whose other exceptions propagate. Contract only: no history, no milestone.
- `Wired.replans`: "... the real watch and the fake clock".

### Test-side change the swap forces (read this before planning)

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

### Tests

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

### Size

About 230 counted lines (card estimate): service about 30, `wired.py` about 3, the helper change about 25, the four
tests and the `claims` helper about 170. The card stops at 400 changed lines (`git diff -M --numstat`, specs and plans
not counted); between 300 and 400 the report names the count.

### Out of scope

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

### Stop conditions

- The token of the run's lease would change (it does not: `reclaim` keeps it).
- An existing test fails for a reason other than the missing clock argument or the fake poster token, or its fix
  would need an assertion edited.
- More than 400 changed lines.

---

## Global Constraints

- Gates, all three green at the end of every task: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); the `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only: no history, no milestone, no implementation, no comparison with `am`.
- `ReplanService(preflight, board, records, pause, watches, clock)`: `clock: Clock` is the last constructor argument;
  construction still reads and writes nothing.
- No existing assertion in `tests/modules/runs/application/services/test_replan_service.py` is edited. Only helper
  bodies and defaults change (`poster_of`, `refused_body`, `TOKEN`, `held_by_other`'s body) and the three direct
  `ReplanService(...)` calls get `w.fakes.clock` as the sixth argument.
- Tests run real code wired as `bootstrap/` wires it; only the clock and the pause are faked; nothing is added to
  `tests/fakes/`. No test sleeps or asserts on the wall clock. Temporary files only through `tempfile` or `tmp_path`.
- Do not touch `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/`, `milestone_preflight_service.py`,
  `RunRecords`, `pyproject.toml`, `uv.lock`, the recordings in `tests/recordings/`.
- The card stops at 400 changed lines (`git diff -M --numstat`, specs and plans not counted); between 300 and 400 the
  report names the count. The estimate is about 230.
- Stop and report (do not work around) when: the token of the run's lease would change; an existing test fails for a
  reason other than the missing clock argument or the poster's token, or its fix needs an assertion edited; more than
  400 changed lines.
- Process safety: never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. A card the run took that the new plan also lists (taken, still `todo`): its key appears once in the swapped keys,
   in the new plan's place, not again at the end. Pinned in Task 2, `test_the_claims_are_those_of_the_new_plan`.
2. The order of the swapped keys: the new plan's keys in their order, then the taken cards' keys in sorted order, so the
   first key `reclaim` refuses is a stable one. Pinned in Task 2,
   `test_a_card_the_run_took_keeps_its_claim_when_it_is_finished` (`answer.keys == [*own, card:a1]`).
3. The lease token, the lease row and every staying claim row are untouched by the swap (a re-insert would show a new
   `claimed_at`). Pinned in Task 2, `test_the_claims_are_those_of_the_new_plan` (clock advanced 5 s first).
4. A swap the store refuses (a poster whose token no open hold has) is a refused read, not a crash, and changes no
   claim. Pinned in Task 2, `test_a_swap_the_store_refuses_is_a_refused_read_and_changes_no_claim`.
5. A refused swap leaves the watch asked and records no `board_replan` notice, and the refusal is told once with the
   same text a preflight would give for that holder. Pinned in Task 3,
   `test_a_claim_lost_between_the_preflight_and_the_swap_refuses_and_changes_no_claim`.

## File structure

- Modify `unlit/modules/runs/application/services/replan_service.py`: the constructor takes `clock`; `_reread` swaps
  the claims after the preflight and answers the new preflight with the swapped keys; `_adopt` takes the keys; a
  module function `_swapped_keys`; docstrings.
- Modify `tests/modules/runs/application/wired.py:272-280`: `Wired.replans` hands `self.fakes.clock`.
- Modify `tests/modules/runs/application/services/test_replan_service.py`: helper bodies (`TOKEN`, `poster_of`,
  `refused_body`, `held_by_other`), the three direct `ReplanService(...)` calls, new helpers (`open_token`, `_POSTED`,
  `claims`, `claimed_by_other`, `freed`, `preflighted_then`) and five new tests at the end of the file.

Facts the tasks rely on (all read in this worktree):

- `RunRecords.reclaim(token: str, claims: Sequence[str]) -> None` (`unlit/modules/runs/application/ports/run_records.py:40`):
  makes the hold's claims exactly `claims` in one step, token, lease and heartbeat unchanged; raises
  `ClaimHeldError(holder)` (`unlit/modules/runs/domain/errors.py:284`, `holder: ClaimHolder`) for the first key in the
  order given that another live lease holds, `RecordsRefusedError` for a store refusal or a token no open hold has;
  nothing changes on either. A key that stays keeps its row.
- `ClaimedError(holder: ClaimHolder, now: datetime)` (`errors.py:253`); `refusal_text` gives
  `ClaimedError: <kind> <name> is being driven by run <run_id>; wait for it, or `unlit pause <run_id>``.
- `card_claim(card_id) -> "card:<card_id>"` in `unlit/modules/runs/application/logic/claim_keys.py`.
- `MilestonePreflight.keys: list[str]`; a `done` subtask is not among a resume preflight's keys.
- `PlanWatchService.taken -> frozenset[str]`, never shrinks; `watch.pick(id)` on an undrifted board takes `id`.
- `MilestoneEngineService.recorded(pre)` yields `RecordedMilestoneRun` whose `token` is the hold's lease token; on exit
  the hold is released (its `run_leases` and `run_claims` rows are deleted).
- `ClaimHolder(key, run_id, pid, host, heartbeat_at)`; `LEASE_STALE_SECONDS = 30.0`.
- `run_claims(project_id, key, run_id, token, claimed_at)`, primary key `(project_id, key)`: one row per key.
- `a_lease_row` (wired.py:489) writes a lease row of token `"their-token"`.
- `CardRunService` already converts `ClaimHeldError` this way (`card_run_service.py:108-109`).

---

### Task 1: `ReplanService` takes the clock, and the test posters carry the hold's token

No behavior changes. The constructor takes `clock: Clock`; the test file's posters carry the token of the run's open
lease so that, once the replan swaps under `poster.token` (Task 2), every existing accepted replan still swaps under a
token an open hold has.

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py:1-73`
- Modify: `tests/modules/runs/application/wired.py:272-280`
- Modify: `tests/modules/runs/application/services/test_replan_service.py:74-75` (`TOKEN`), `:115-121` (`poster_of`),
  `:208`, `:333-335`, `:455-457` (the three `ReplanService(...)` calls), `:744-749` (`refused_body`)

**Interfaces:**
- Consumes: `Clock` from `unlit/kernel/time.py` (`.now() -> datetime`).
- Produces: `ReplanService.__init__(self, preflight, board, records, pause, watches, clock: Clock)`, storing
  `self._clock`; test helpers `open_token(w: Wired, run: str) -> str | None`, `_POSTED: dict[tuple[Path, str], str]`;
  `poster_of(w, pre)` builds its poster under `open_token(w, pre.run_id) or TOKEN` and remembers it in `_POSTED`;
  `refused_body(w, pre, detail)` uses `_POSTED.get((w.app.settings.data_dir, pre.run_id), TOKEN)`.

- [ ] **Step 1: Hand the clock in the tests (the failing change)**

In `tests/modules/runs/application/wired.py`, replace `Wired.replans` (lines 272-280) with:

```python
    def replans(self, pause: Pause | None = None) -> ReplanService:
        """A replan over `milestone_preflights()`, the program's board, the program's records, `pause`, the real watch
        and the fake clock, as `bootstrap/` builds it. With no `pause` it pauses with `unscripted(self)`, so a replan
        that waits for its board in a test that scripted no wait fails that test instead of hanging the suite."""
        ports = self.app.ports.runs
        return ReplanService(
            self.milestone_preflights(), ports.board, ports.records, unscripted(self) if pause is None else pause,
            PlanWatchService, self.fakes.clock,
        )
```

In `tests/modules/runs/application/services/test_replan_service.py`:

Line 208 (in `reading`), replace

```python
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService), reads
```

with

```python
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService, w.fakes.clock), reads
```

Lines 333-335 (in `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`), replace

```python
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), keeping(handed),
    ).watch(pre)
```

with

```python
    watch = ReplanService(
        w.milestone_preflights(), w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), keeping(handed),
        w.fakes.clock,
    ).watch(pre)
```

Lines 455-457 (in `test_a_replan_makes_the_preflight_off_the_loop`), replace

```python
    service = ReplanService(
        preflights, w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), PlanWatchService,
    )
```

with

```python
    service = ReplanService(
        preflights, w.app.ports.runs.board, w.app.ports.runs.records, unscripted(w), PlanWatchService, w.fakes.clock,
    )
```

- [ ] **Step 2: Run the file to see it fail**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -x`
Expected: FAIL with `TypeError: ReplanService.__init__() takes 6 positional arguments but 7 were given`.

- [ ] **Step 3: The constructor takes the clock**

In `unlit/modules/runs/application/services/replan_service.py`, add the import after
`from unlit.kernel.stop import StopSignal`:

```python
from unlit.kernel.time import Clock
```

Replace the class docstring and `__init__` (lines 56-73) with:

```python
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only writes are
    the one `board_replan` notice of each replan that plans again, and the `board_change_refused` notice and the
    milestone card's comment of each told refusal, all made by the `waited` given, the notices through `records` and
    the comment through the poster's outbox; nothing else is written to the board, and nothing to git. Time is read
    from `clock`.
    """

    def __init__(
        self, preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords, pause: Pause,
        watches: WatchFactory, clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._board = board
        self._records = records
        self._pause = pause
        self._watches = watches
        self._clock = clock
```

- [ ] **Step 4: The test posters carry the token of the run's open lease**

In `tests/modules/runs/application/services/test_replan_service.py`, replace lines 74-75:

```python
TOKEN = "the-replan-lease-token"
"""The lease token of the poster `poster_of` builds; it only enters the comment key."""
```

with:

```python
TOKEN = "the-replan-lease-token"
"""The lease token of the poster `poster_of` builds while no lease of the run is open."""
_POSTED: dict[tuple[Path, str], str] = {}
"""The token of the last poster `poster_of` built, by the store's folder and the run."""
```

Replace `poster_of` (lines 115-121) with:

```python
def open_token(w: Wired, run: str) -> str | None:
    """The token of the open lease of the run `run` in `w`'s store, `None` when none is open. Read over a plain
    connection, so a store stamped with another schema version, or locked for writing, is read too."""
    path = w.app.settings.data_dir / "runs.db"
    if not path.exists():
        return None
    with contextlib.closing(sqlite3.connect(path)) as connection:
        row = connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (run,)).fetchone()
    return None if row is None else str(row[0])


def poster_of(w: Wired, pre: MilestonePreflight) -> RunCommentService:
    """A poster of the run of `pre` under the token of its open lease (`TOKEN` when none is open), over the program's
    outbox, board and clock, as `bootstrap/` builds the engine's poster. The token is remembered for `refused_body`."""
    token = open_token(w, pre.run_id) or TOKEN
    _POSTED[(w.app.settings.data_dir, pre.run_id)] = token
    ports = w.app.ports.runs
    return RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id, token,
    )
```

Replace `refused_body` (lines 744-749) with:

```python
def refused_body(w: Wired, pre: MilestonePreflight, detail: str) -> str:
    """The body of the milestone card's comment of the refusal `detail` in the run of `pre`, under the token of the last
    poster `poster_of` built for that run (`TOKEN` when it built none)."""
    return compose_board_refused(
        run_id=pre.run_id, token=_POSTED.get((w.app.settings.data_dir, pre.run_id), TOKEN), milestone_id=w.ids["M"],
        detail=detail, polls=BOARD_WAIT_POLLS, seconds=BLOCKER_POLL_SECONDS,
    ).body
```

Why this shape: `refused_body` is called in assertions after the hold was released, when `run_leases` no longer has the
row, so it reads the remembered token; it never derives the token from the posted comment (that would make the key
check tautological). `open_token` uses a plain `sqlite3` connection, like `stamped`, because
`test_a_busy_store_is_a_refused_read` builds its poster while the store is stamped with schema version 1000 and
`test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` while another connection holds `BEGIN IMMEDIATE`.

- [ ] **Step 5: Run the file to see it pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test (no assertion was edited).

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/wired.py \
  tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan takes the clock and the test posters carry the hold's token"
```

---

### Task 2: a replan swaps the run's claims to the new plan's and the taken cards'

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (imports, class docstring, `replan` docstring and
  body, `_reread`, `_adopt`, new `_swapped_keys`)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (new helper `claims`, three new tests at the
  end of the file)

**Interfaces:**
- Consumes: `ReplanService(..., clock)` and the test helpers `open_token`, `poster_of`, `TOKEN` from Task 1;
  `RunRecords.reclaim(token: str, claims: Sequence[str]) -> None`; `card_claim(card_id: str) -> str`.
- Produces: `ReplanService._reread(self, pre, watch, token: str, *, waited: Waited, accepted, commands,
  allow_no_verification) -> tuple[MilestonePreflight, list[str]] | None` (the new preflight and the swapped keys);
  `ReplanService._adopt(self, pre, watch, new, keys: list[str], waited) -> MilestonePreflight`;
  `_swapped_keys(keys: Sequence[str], taken: Collection[str]) -> list[str]`; test helper
  `claims(w: Wired) -> dict[str, tuple[str, str, str]]` (`key -> (run_id, token, claimed_at)`). Task 3 adds a
  `try/except ClaimHeldError` around the `reclaim` call inside `_reread`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_replan_service.py`:

```python
def claims(w: Wired) -> dict[str, tuple[str, str, str]]:
    """Each `run_claims` row of `w`'s store, of every run, as `key -> (run_id, token, claimed_at)`."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT key, run_id, token, claimed_at FROM run_claims").fetchall()
    return {row["key"]: (row["run_id"], row["token"], row["claimed_at"]) for row in rows}


def test_the_claims_are_those_of_the_new_plan():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)

    with w.engine().recorded(pre) as run:
        taken = watch.pick(w.ids["a1"])
        ids = {**w.ids, **four_changes(w)}
        w.fakes.clock.advance(5)
        before = claims(w)
        answer = replan_of(w, pre, watch)
        after = claims(w)
        lease = open_token(w, pre.run_id)

    left, joined, a1 = card_claim(ids["a2"]), card_claim(ids["n1"]), card_claim(ids["a1"])
    stayed = [card_claim(ids[title]) for title in ("M", "A", "a1", "B", "b1")]
    assert isinstance(answer, MilestonePreflight)
    assert (taken, left in before, left in after, after[joined][:2], lease) == (
        True, True, False, (pre.run_id, run.token), run.token,
    )
    assert [after[key] for key in stayed] == [before[key] for key in stayed]
    assert set(answer.keys) == {key for key, (owner, _token, _at) in after.items() if owner == pre.run_id}
    assert (answer.keys.count(a1), len(answer.keys)) == (1, len(set(answer.keys)))


def test_a_card_the_run_took_keeps_its_claim_when_it_is_finished():
    w = two_stories()
    pre = fresh(w)
    watch = w.replans().watch(pre)
    a1 = card_claim(w.ids["a1"])

    with w.engine().recorded(pre) as run:
        taken = watch.pick(w.ids["a1"])
        finished(w, "a1")
        marked(w, "a1", "done")
        with_a3(w)
        w.fakes.clock.advance(5)
        before = claims(w)
        answer = replan_of(w, pre, watch)
        own = resume_of(w, pre).keys
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    assert (taken, a1 in own, w.ids["a1"] in remaining_ids(answer), answer.keys) == (True, False, False, [*own, a1])
    assert (after[a1], before[a1][:2]) == (before[a1], (pre.run_id, run.token))


def test_a_swap_the_store_refuses_is_a_refused_read_and_changes_no_claim():
    w = two_stories()
    pre = fresh(w)
    poster = poster_of(w, pre)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_a3(w)
        before = claims(w)
        answer = replan_of(w, pre, pause=pauses, poster=poster)
        after = claims(w)

    assert isinstance(answer, PlanRefused)
    assert (poster.token, answer.detail.startswith("RecordsRefusedError: "), after, replan_notices(w)) == (
        TOKEN, True, before, [],
    )
    assert (told(w), pauses.seconds) == ([answer.detail], [60.0] * 29)


def test_a_held_card_freed_after_two_reads_is_then_claimed_and_planned():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses({2: lambda: freed(w)})
    a1 = card_claim(w.ids["a1"])

    with w.engine().recorded(pre) as run:
        with_a3(w)
        held_by_other(w, 12)
        answer = replan_of(w, pre, pause=pauses)
        after = claims(w)

    assert isinstance(answer, MilestonePreflight)
    assert (pauses.seconds, a1 in answer.keys, after[a1][:2], len(replan_notices(w))) == (
        [60.0, 60.0], True, (pre.run_id, run.token), 1,
    )
```

The fourth test needs `freed`; add it, and split `held_by_other`'s body into `claimed_by_other` (Task 3 claims another
key with it). Replace `held_by_other` (the function right after `AGES`, lines 1023-1034 before this task's appends) with:

```python
def held_by_other(w: Wired, age: float) -> None:
    """`OTHER`'s lease, of this process on `HERE`, beating `age` seconds before the time `w`'s clock reads, and beside
    it `OTHER`'s claim of `a1`, claimed at that time, written straight into the store."""
    claimed_by_other(w, card_claim(w.ids["a1"]), age)


def claimed_by_other(w: Wired, key: str, age: float) -> None:
    """`OTHER`'s lease, of this process on `HERE`, beating `age` seconds before the time `w`'s clock reads, and beside
    it `OTHER`'s claim of `key`, claimed at that time, written straight into the store."""
    now = w.fakes.clock.now()
    a_lease_row(w, LeaseHolder(OTHER, os.getpid(), HERE, now - timedelta(seconds=age)))
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO run_claims (project_id, key, run_id, token, claimed_at)"
            " SELECT project_id, ?, run_id, token, ? FROM run_leases WHERE run_id = ?",
            (key, now.isoformat(), OTHER),
        )
        connection.commit()


def freed(w: Wired) -> None:
    """`OTHER`'s claims and lease deleted straight from the store."""
    with w.app.run_store.connect() as connection:
        connection.execute("DELETE FROM run_claims WHERE run_id = ?", (OTHER,))
        connection.execute("DELETE FROM run_leases WHERE run_id = ?", (OTHER,))
        connection.commit()
```

Notes for the reader of these tests:
- The clock moves 5 s (under `LEASE_STALE_SECONDS`, so the run's own lease stays live) before the claims are read, so a
  staying row that was deleted and inserted again would carry another `claimed_at`.
- In the fourth test `held_by_other` replaces this run's own `card:a1` row (one row per key), and `freed` deletes it, so
  the row the assertion reads exists only if the swap took `card:a1`.
- In the third test the poster is built before the hold opens, so it carries `TOKEN`, a token no open hold has.

- [ ] **Step 2: Run the new tests to see them fail**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k "claims_are_those or keeps_its_claim or store_refuses or freed_after_two"`
Expected: FAIL, all four: `left in after` is `True` (nothing is released); `answer.keys` lacks `card:a1`; the third
answers a `MilestonePreflight`, not `PlanRefused`; the fourth raises `KeyError: 'card:...'` on `after[a1]`.

- [ ] **Step 3: Implement the swap**

In `unlit/modules/runs/application/services/replan_service.py`, add the import after
`from unlit.modules.runs.application.logic.built_tree import missed_marks`:

```python
from unlit.modules.runs.application.logic.claim_keys import card_claim
```

In the class docstring, replace

```
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only writes are
    the one `board_replan` notice of each replan that plans again, and the `board_change_refused` notice and the
    milestone card's comment of each told refusal, all made by the `waited` given, the notices through `records` and
    the comment through the poster's outbox; nothing else is written to the board, and nothing to git. Time is read
    from `clock`.
```

with

```
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only writes are
    the one claim swap and the one `board_replan` notice of each replan that plans again, and the
    `board_change_refused` notice and the milestone card's comment of each told refusal, all made by the `waited`
    given, the swap and the notices through `records` and the comment through the poster's outbox; nothing else is
    written to the board, and nothing to git. Time is read from `clock`.
```

Replace the first four paragraphs of the `replan` docstring (from `"""The preflight in force` down to and including the
line `heartbeat age. A refused preflight leaves `watch` asked. A refused pick leaves `watch` not asked, so the next`)
with:

```
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's
        watch; `PlanRefused` when the board stays misshapen; `None` when a stop was requested on `stop`. `poster` posts
        the run's comments, and its `token` is the token of the run's hold.

        Before every read, the first included, `stop.stop_requested()` is asked; when it answers true the answer is
        `None` and nothing more is read, written or paused.

        One read: when `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True`
        the answer is `pre` itself, nothing is swapped or recorded and `waited` is not called. Otherwise, with no pick
        when `watch.asked` is true, the resume preflight of the run `pre.run_id` at `pre.root` is made on a worker
        thread with `accepted`, `commands` and `allow_no_verification`, as `unlit resume` makes it. Then the run's
        claims are swapped in one `waited` call, `records.reclaim(poster.token, keys)`: `keys` are the new preflight's
        `keys` in their order, then `card_claim` of each id of `watch.taken`, read after the preflight answered, in
        sorted order, each key once, a key already listed keeping its first place; so a card the run took keeps its
        claim when it is finished. Then exactly one notice is recorded through `waited`, by
        `record_notice("warning", payload)` with no story id and no card id, in the run the calling context holds: the
        payload is exactly `code` `board_replan`, `text` (one plain sentence naming how many cards joined and how many
        left), and `added` and `removed`, the two sorted lists of `plan_changes(pre.plan, new plan, watch.taken)`. No
        comment is written. Only after the notice is `watch.replanned` given the new milestone node, the subtask ids of
        its `missed_marks` and the id of every remaining subtask of the new plan, in census order; and the answer is
        `pre` with `milestone_card`, `plan`, `levels`, `tips` and `warnings` of the new preflight, `keys` the swapped
        `keys`, every other field `pre`'s.

        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `BoardError` (the board refused a
        read), `WorkflowStepError` or any of its subclasses (git failed in a lookup of finished cards) or
        `RecordsRefusedError` (the store refused a read), or when its swap raises `RecordsRefusedError` (the store
        refused the swap, a token no open hold has included); its text is `refusal_text(error)`, that is
        `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid, host and
        heartbeat age. A refused swap changes no claim and records no `board_replan` notice. A refused preflight or
        swap leaves `watch` asked. A refused pick leaves `watch` not asked, so the next
```

The next line of the existing docstring (`read makes the pick again, and when that pick answers `True` the answer is
`pre` itself with nothing more`) and everything after it stay, except: in the last paragraph replace

```
        Any other exception, of the pick, the preflight, `record_notice` (`LeaseLostError`, `ValueError`), `post`
```

with

```
        Any other exception, of the pick, the preflight, `reclaim` (`LeaseLostError`), `record_notice`
        (`LeaseLostError`, `ValueError`), `post`
```

and rewrap that paragraph to at most 120 columns (a few words move between lines; no word changes).

Replace the body of `replan` (from `refused, in_a_row, last = 0, 0, ""` to `return None`) with:

```python
        refused, in_a_row, last = 0, 0, ""
        told: set[str] = set()
        while not stop.stop_requested():
            try:
                read = await self._reread(
                    pre, watch, poster.token, waited=waited, accepted=accepted, commands=commands,
                    allow_no_verification=allow_no_verification,
                )
            except _REFUSED as error:
                text = refusal_text(error)
            else:
                if read is None:
                    return pre
                new, keys = read
                return await self._adopt(pre, watch, new, keys, waited)
            if text not in told and await self._tell(pre, poster, text, waited):
                told.add(text)
            refused += 1
            in_a_row = in_a_row + 1 if text == last else 1
            last = text
            if in_a_row >= BOARD_WAIT_POLLS or refused >= BOARD_WAIT_LIMIT:
                return PlanRefused(text)
            await self._pause(BLOCKER_POLL_SECONDS)
        return None
```

Replace `_reread` with:

```python
    async def _reread(
        self, pre: MilestonePreflight, watch: PlanWatchService, token: str, *, waited: Waited,
        accepted: CardNode | None, commands: Sequence[str], allow_no_verification: bool,
    ) -> tuple[MilestonePreflight, list[str]] | None:
        if not watch.asked and await asyncio.to_thread(watch.pick, None):
            return None
        new = await asyncio.to_thread(
            self._preflight.preflight,
            None,
            root=pre.root,
            resume_run_id=pre.run_id,
            accepted=accepted,
            commands=commands,
            allow_no_verification=allow_no_verification,
        )
        keys = _swapped_keys(new.keys, watch.taken)
        await waited(partial(self._records.reclaim, token, keys))
        return new, keys
```

Replace `_adopt` with:

```python
    async def _adopt(
        self, pre: MilestonePreflight, watch: PlanWatchService, new: MilestonePreflight, keys: list[str],
        waited: Waited,
    ) -> MilestonePreflight:
        changes = plan_changes(pre.plan, new.plan, watch.taken)
        await waited(partial(self._records.record_notice, "warning", _notice(changes)))
        remaining = [subtask.id for story in new.plan.stories for subtask in remaining_subtasks(story)]
        watch.replanned(new.milestone_card, _built(new), remaining)
        return dataclasses.replace(
            pre,
            milestone_card=new.milestone_card,
            plan=new.plan,
            levels=new.levels,
            tips=new.tips,
            keys=keys,
            warnings=new.warnings,
        )
```

Add after `_built`:

```python
def _swapped_keys(keys: Sequence[str], taken: Collection[str]) -> list[str]:
    return list(dict.fromkeys([*keys, *(card_claim(card) for card in sorted(taken))]))
```

Why the swap sits in `_reread`: `_reread` is called inside the `try` whose `except _REFUSED` makes refused reads, so a
`RecordsRefusedError` of the swap is a refused read with no new branch; `_adopt` runs in the `else`, outside it.

- [ ] **Step 4: Run the new tests to see them pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k "claims_are_those or keeps_its_claim or store_refuses or freed_after_two"`
Expected: PASS, 4 tests.

If `test_a_card_the_run_took_keeps_its_claim_when_it_is_finished` fails inside the replan with a refusal of the resume
preflight (a `PlanRefused` or an `unscripted` failure naming `a1`), the board shape is the cause, not the swap: report
it with the refusal text; do not change the swap.

- [ ] **Step 5: Run the whole file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test. An existing test that fails here is a stop condition (see Global Constraints): report it,
do not edit its assertion.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py \
  tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan swaps the run's claims to the new plan's and the taken cards'"
```

---

### Task 3: a key another run took between the preflight and the swap is a refused read

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (errors import, `_reread`, `replan` docstring)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (new helper `preflighted_then`, one new test
  at the end of the file)

**Interfaces:**
- Consumes: from Task 2, `_reread(...)` with its `await waited(partial(self._records.reclaim, token, keys))` line,
  test helpers `claims`, `claimed_by_other`; from Task 1, `self._clock`, `poster_of`, `refused_body`; existing
  `ClaimedError(holder, now)`, `ClaimHeldError` (`unlit/modules/runs/domain/errors.py:284`, attribute `holder`),
  `refusal_text`, `told`, `refused_comments`, `replan_notices`, `Pauses`, `OTHER`, `HERE`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Write the failing test**

Append to the end of `tests/modules/runs/application/services/test_replan_service.py`:

```python
def preflighted_then(
    w: Wired, monkeypatch: pytest.MonkeyPatch, pause: Pause, then: Callable[[], object],
) -> ReplanService:
    """A replan as `w.replans(pause)` builds it, whose preflight makes the real preflight, then calls `then` before it
    answers."""
    preflights = w.milestone_preflights()
    real = preflights.preflight

    def answered(*args: Any, **kwargs: Any) -> MilestonePreflight:
        new = real(*args, **kwargs)
        then()
        return new

    monkeypatch.setattr(preflights, "preflight", answered)
    ports = w.app.ports.runs
    return ReplanService(preflights, ports.board, ports.records, pause, PlanWatchService, w.fakes.clock)


def test_a_claim_lost_between_the_preflight_and_the_swap_refuses_and_changes_no_claim(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    ids: dict[str, str] = {}
    seen: list[tuple[object, ...]] = []

    def snapshot() -> None:
        seen.append((claims(w), replan_notices(w), watch.asked))
        stop.request("pause")

    pauses = Pauses({1: snapshot})
    service = preflighted_then(w, monkeypatch, pauses, lambda: claimed_by_other(w, card_claim(ids["a3"]), 12))
    watch = service.watch(pre)

    with w.engine().recorded(pre):
        ids.update(with_a3(w))
        before = claims(w)
        now = w.fakes.clock.now()
        answer = replan_of(w, pre, watch, service=service, stop=stop)

    a3 = card_claim(ids["a3"])
    holder = ClaimHolder(a3, OTHER, os.getpid(), HERE, now - timedelta(seconds=12))
    text = refusal_text(ClaimedError(holder, now))
    [(after, notices, asked)] = seen
    assert (answer, pauses.seconds, notices, asked) == (None, [60.0], [], True)
    assert after == {**before, a3: (OTHER, "their-token", now.isoformat())}
    assert text == f"ClaimedError: card {ids['a3']} is being driven by run {OTHER}; wait for it, or `unlit pause {OTHER}`"
    assert (told(w), refused_comments(w)) == ([text], [refused_body(w, pre, text)])
```

Notes: `a3` joins the plan, so this run does not hold `card:a3` yet and the injected row does not replace a row of the
run's own (one row per key). The keys go to `reclaim` in the new plan's order, and `card:a3` is the only one another run
holds, so the `ClaimHeldError` names it. The first pause takes the snapshot and requests the stop, so the replan
answers `None` after one refused read.

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k claim_lost_between`
Expected: FAIL: `ClaimHeldError: card:<a3> is held by the live lease of run the-other-run` propagates out of
`asyncio.run` (it is not a refused error yet).

- [ ] **Step 3: Raise the swap's `ClaimHeldError` as a `ClaimedError`**

In `unlit/modules/runs/application/services/replan_service.py`, add `ClaimHeldError` to the import from
`unlit.modules.runs.domain.errors`, right after `ClaimedError,`:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    ClaimHeldError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    WorkflowStepError,
)
```

In `_reread`, replace

```python
        keys = _swapped_keys(new.keys, watch.taken)
        await waited(partial(self._records.reclaim, token, keys))
        return new, keys
```

with

```python
        keys = _swapped_keys(new.keys, watch.taken)
        try:
            await waited(partial(self._records.reclaim, token, keys))
        except ClaimHeldError as error:
            raise ClaimedError(error.holder, self._clock.now()) from error
        return new, keys
```

`ClaimHeldError` stays out of `_REFUSED`: only the converted `ClaimedError` is a refused read, and it is raised inside
the `try` of `replan`.

In the `replan` docstring, replace the line

```
        refused the swap, a token no open hold has included); its text is `refusal_text(error)`, that is
```

with

```
        refused the swap, a token no open hold has included) or `ClaimHeldError` (another run's live lease took a key
        since the preflight), which is raised as `ClaimedError(error.holder, clock.now())`, the clock read once; its
        text is `refusal_text(error)`, that is
```

- [ ] **Step 4: Run it to see it pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k claim_lost_between`
Expected: PASS.

- [ ] **Step 5: Run the whole file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test.

- [ ] **Step 6: Lint, architecture, size**

Run: `uv run ruff check && uv run xarch check --strict && git diff -M --numstat dev...HEAD -- unlit tests`
Expected: both clean; the counted lines (`unlit/` and `tests/`, plans and specs excluded) sum to well under 400 (about
230). If the sum is between 300 and 400, name it in the report; above 400 is a stop condition. If the base branch is not
`dev`, use the branch this card's branch was cut from.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py \
  tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a key taken between the preflight and the swap is a refused read"
```

---

## Self-review

**Spec coverage.**
- Constructor with `clock` last, construction writes nothing: Task 1 Step 3.
- Step 4 of one read (one `reclaim` through `waited`, keys = new keys then sorted taken, each once, `watch.taken` read
  after the preflight): Task 2 Step 3 (`_reread`, `_swapped_keys`); pinned by
  `test_the_claims_are_those_of_the_new_plan` (dedupe, rows) and
  `test_a_card_the_run_took_keeps_its_claim_when_it_is_finished` (order, finished card kept).
- Step 5, the answer's `keys` are the swapped keys: Task 2 Step 3 (`_adopt(..., keys, ...)`); asserted in both tests.
- Placement inside the refusal-catching `try`: Task 2 Step 3 (swap in `_reread`) and Task 3 Step 3 (conversion in
  `_reread`, `ClaimHeldError` not in `_REFUSED`).
- Observable consequences: left key gone, joined key this run's under the hold's token, staying row unchanged, lease
  token unchanged: `test_the_claims_are_those_of_the_new_plan`; taken-and-done kept:
  `test_a_card_the_run_took_keeps_its_claim_when_it_is_finished`; one transaction: `reclaim` is one call (runstore,
  out of scope to retest).
- Swap refused by another run: `test_a_claim_lost_between_the_preflight_and_the_swap_refuses_and_changes_no_claim`
  (no claim changed but the injected one, no `board_replan`, watch asked, one told text equal to `refusal_text` of the
  `ClaimedError`, one comment, `[60.0]`, `None`). Counted toward the limits like any refused read: the same loop counts
  it; the held-card case through the preflight is `test_a_held_card_freed_after_two_reads_is_then_claimed_and_planned`.
- Swap refused by the store: `test_a_swap_the_store_refuses_is_a_refused_read_and_changes_no_claim`.
- `LeaseLostError` and other exceptions of `reclaim` propagate: nothing catches them (only `_REFUSED` and, in Task 3,
  `ClaimHeldError`); documented in the docstring. `CancelledError` is never caught; `waited` finishes the swap.
- Docstrings: class (Task 1 clock sentence, Task 2 swap), `replan` (Task 2 step 4, keys, refused swap, `reclaim` in
  the exceptions list; Task 3 `ClaimHeldError`), `Wired.replans` (Task 1).
- Test-side change: `poster_of` reads the open lease's token, `refused_body` reads the remembered one, `TOKEN` kept as
  the fallback, the three direct calls get `w.fakes.clock`: Task 1. The token is never derived from the posted comment.
  `replan_of` and `replanned` need no change, because `replan_of`'s default poster is `poster_of`, which now reads the
  open lease itself; this also covers the three tests that call `poster_of` directly inside the hold (lines 359, 466,
  548).
- Four named tests: all present with the spec's names; one extra test for the store refusal (Review Focus 4).

**Placeholder scan.** No "TBD", no "similar to"; every code step carries its code.

**Type consistency.** `_reread(..., token: str, *, waited, accepted, commands, allow_no_verification) ->
tuple[MilestonePreflight, list[str]] | None` in Task 2 and Task 3; `_adopt(pre, watch, new, keys, waited)`;
`claims(w) -> dict[str, tuple[str, str, str]]`; `claimed_by_other(w, key, age)`; `open_token(w, run) -> str | None`;
`_POSTED` keyed by `(Path, str)`; `preflighted_then(w, monkeypatch, pause, then) -> ReplanService`.

**Review Focus.** Five lines, each with its test in the owning task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fa56fc37 -->
