# 7.2 tests: two milestones that hold each other up both end — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin, over a real wired board run, that two milestone runs that wait on each other each give up after `BOARD_WAIT_POLLS` refused reads, end `escalated` with the refusal as their detail, build nothing they were refused, and the board run returns.

**Architecture:** Two integration tests appended to `tests/modules/runs/application/services/test_board_run_service.py`, plus one small local helper (`counting`) for the scripted replan pause both use. No file of `unlit/` changes. The ordering of the two concurrent runs is fixed by `threading.Event`s, each waited at most `HANG_GUARD`, set from inside the fake agent's phase calls and from an observing spy on `records.live_claim`.

**Tech Stack:** Python 3, pytest (`monkeypatch`), asyncio, threading; the repository's wired program (`tests/modules/runs/application/wired.py`) and milestone program helpers (`tests/modules/runs/application/services/milestone_program.py`).

**Spec:** `docs/superpowers/specs/7-2-tests-two-8de78174.md` (prepended below).

---

## The spec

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

---

## Global Constraints

- Tests only: no file of `unlit/` changes. No edit of `tests/fakes/`, `wired.py`, `milestone_program.py`, `tests/architecture/`, `ruff.toml`, `tests/recordings/` or any existing assertion.
- No `#` comments in `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- No sleep, no wall clock: every wait is a `threading.Event` waited at most `HANG_GUARD`, its result asserted. `await asyncio.sleep(0)` (one turn of the loop) is allowed and already used in this file.
- Nothing added to `tests/fakes/`. Temporary files only through `tmp_path`/`tempfile` (these tests write none of their own).
- Never loosen a guard, a gate or an existing test.
- About 190 changed lines; above 300 name the count in the commit message, above 400 changed lines (`git diff -M --numstat`, specs and plans not counted) stop: the split is one test per card.
- If either test fails, that is a defect of an earlier card: stop and report the test and what it shows. Do not edit `unlit/` and do not weaken an assertion.
- If the deadlock of Test 1 can only be shown by letting one run know the other waits on it (any change of `unlit/`, or a hook beyond the observing spy), stop and say so.
- Inside a step run only `uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py` (or `-k` the names), `uv run ruff check` and `uv run xarch check --strict`; never the whole suite.

## Review Focus

1. A run that ends before the other's 30th read frees its claims, so the other's next read is accepted and it builds a moved card. Expected: neither ends before both 30th reads found the other's claim. Pinned in Task 1 by the `live_claim` spy (both give-up events asserted `True`) and by the assertion that neither moved card is implemented.
2. A run that reads the board between the two moves plans without its moved-out card and frees it. Expected: both cards in hand stay in hand until both moves are made. Pinned in Task 1 by the `first`/`second` events, both asserted `True`.
3. The spy counts a non-`None` `live_claim` made by someone else with `excluding` one of the run ids (the board loop's `_judged_claims` passes `excluding=holder.run_id`), which would shift the 30th count. Expected: only the replan preflight's refused reads are counted; at the start no run conflicts, so those board-loop calls answer `None` and are not counted. Pinned in Task 1 by the exact pause count `2 * (BOARD_WAIT_POLLS - 1)` and the exact detail texts: a shifted count would release a run early and fail assertion 1 or 6.
4. A chain left broken after a move makes the refusal the chain rule, not the claim. Expected: each story is one chain after its move. Pinned in Task 1 by the `rechained` calls and the exact `ClaimedError` texts of both details and both warnings.
5. Test 2 scripting the board loop's pause would let the loop re-read before milestone 1 ends and set milestone 2 aside differently. Expected: the loop pauses with `endless` (the default of `w.board_runs`) and wakes only when milestone 1 ends. Pinned in Task 2 by passing only `replans=` to `w.board_runs` and asserting `recorded(w) == [mint_run_id(m1, NOW)]` and milestone 2's exact `blocked` entry.

---

### Task 1: Two milestones that swap a card both end escalated and build neither twice

**Files:**
- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (imports at lines 35-40; append after the last test, which ends at line 1205)

**Interfaces:**
- Consumes (already in the file or the wired program): `a_board`, `milestone`, `a_prefix`, `run_board`, `statuses`, `HANG_GUARD`, `joined`, `playing`, `phases`, `written`, `moved`, `rechained`, `CardSeed`, `mint_run_id`, `NOW`, `BLOCKER_POLL_SECONDS`, `Pause` (from `board_run_service`), `w.board_runs(replans=...)`, `w.replans(pause)`, `w.app.ports.runs.records.live_claim(keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None`.
- Produces: `BOARD_WAIT_POLLS` imported from `unlit.modules.runs.application.services.replan_service`; `ClaimHolder` imported from `unlit.modules.runs.domain.claims`; the helper `counting(pauses: list[float]) -> Pause`, used again by Task 2.

- [ ] **Step 1: Add the imports**

In the import block, add `ClaimHolder` and `BOARD_WAIT_POLLS` in sorted position (ruff's isort order). The block from line 33 becomes:

```python
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
from unlit.modules.runs.application.services.board_run_service import (
    BLOCKER_POLL_SECONDS,
    UNREADABLE_POLLS,
    BoardRunService,
    Pause,
)
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import BoardPreflight
```

- [ ] **Step 2: Append the helper and the test**

Append at the end of the file (two blank lines after the last test):

```python
def counting(pauses: list[float]) -> Pause:
    """A replan pause that appends the seconds it is given to `pauses` and returns after one turn of the event loop."""

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        await asyncio.sleep(0)

    return pause


def test_two_milestones_that_swap_a_card_both_end_escalated_and_build_neither_twice(monkeypatch):
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    r1, r2 = mint_run_id(m1, NOW), mint_run_id(m2, NOW)
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m1))
    joined(w, CardSeed("Story 2 subtask 2", parent="Story 2", blocked_by=["Story 2 subtask 1"]), prefix=a_prefix(m2))
    first, second = threading.Event(), threading.Event()
    gave_up = {r1: threading.Event(), r2: threading.Event()}
    other = {r1: r2, r2: r1}
    refused = {r1: 0, r2: 0}
    came: dict[str, bool] = {}
    pauses: list[float] = []

    def send_first() -> None:
        moved(w, "Story 1 subtask 2", "Story 2")
        rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")
        first.set()
        came["second"] = second.wait(HANG_GUARD)

    def send_second() -> None:
        came["first"] = first.wait(HANG_GUARD)
        moved(w, "Story 2 subtask 2", "Story 1")
        rechained(w, "Story 2 subtask 2", "Story 1 subtask 1")
        second.set()

    playing(w, calls={
        ("Story 1 subtask 1", "implement"): send_first,
        ("Story 2 subtask 1", "implement"): send_second,
    })
    records = w.app.ports.runs.records
    real = records.live_claim

    def live_claim(keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        holder = real(keys, excluding=excluding)
        if holder is not None and excluding in refused:
            refused[excluding] += 1
            if refused[excluding] == BOARD_WAIT_POLLS:
                gave_up[excluding].set()
                came[excluding] = gave_up[other[excluding]].wait(HANG_GUARD)
        return holder

    monkeypatch.setattr(records, "live_claim", live_claim)

    payload = run_board(w, w.board_runs(replans=w.replans(counting(pauses))), max_concurrent=2)

    one, two = w.ids["Story 1 subtask 2"], w.ids["Story 2 subtask 2"]
    texts = [
        f"ClaimedError: card {two} is being driven by run {r2}; wait for it, or `unlit pause {r2}`",
        f"ClaimedError: card {one} is being driven by run {r1}; wait for it, or `unlit pause {r1}`",
    ]
    refusals = [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]
    implemented = [title for title, phase in phases(w) if phase == "implement"]
    assert (payload["ok"], statuses(payload)) == (False, [(m1, "escalated"), (m2, "escalated")])
    assert [entry["detail"] for entry in payload["milestones"]] == texts
    assert came == {"first": True, "second": True, r1: True, r2: True}
    assert pauses == [BLOCKER_POLL_SECONDS] * 2 * (BOARD_WAIT_POLLS - 1)
    assert sorted(refusals) == sorted(texts)
    assert (implemented.count("Story 1 subtask 2"), implemented.count("Story 2 subtask 2")) == (0, 0)
    assert len(implemented) == len(set(implemented))
```

Notes for the engineer:
- `send_first` runs on `r1`'s lane thread, `send_second` on `r2`'s. `moved` and `rechained` change the working directory while they run, so only one runs at a time: `send_second` waits for `first` before it moves.
- The spy runs on the worker thread of the replan's preflight read (`asyncio.to_thread`), so waiting there blocks no event loop. It only observes: it returns the real answer unchanged.
- The replan preflight passes `excluding=<the run's own id>` (`unlit/modules/runs/application/services/milestone_preflight_service.py:169`); the board loop's first check passes `None`. Only non-`None` answers with `excluding` in `{r1, r2}` are counted.
- A run's `PlanRefused` comes at its 30th refused read with no pause after it, so each run pauses `BOARD_WAIT_POLLS - 1` times.

- [ ] **Step 3: Run the test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k test_two_milestones_that_swap_a_card_both_end_escalated_and_build_neither_twice`
Expected: PASS (1 passed). The behavior was built by earlier cards; this card pins it. If it FAILS, stop: that is a defect of an earlier card. Report the test and what the failure shows; do not edit `unlit/` and do not weaken an assertion. If it hangs, `timeout` ends it; report that a `HANG_GUARD` wait or the board run never returned.

- [ ] **Step 4: Check that the test can fail (RED check, then revert)**

Temporarily change `BOARD_WAIT_POLLS - 1` in the `pauses` assertion to `BOARD_WAIT_POLLS`, run the command of Step 3, and confirm it FAILS on that assertion; then put `BOARD_WAIT_POLLS - 1` back and run Step 3 again: PASS.

- [ ] **Step 5: Run the checks**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If ruff reorders imports (I001), apply its order with `uv run ruff check --fix tests/modules/runs/application/services/test_board_run_service.py` and re-run.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_board_run_service.py
git commit -m "test(runs): two milestones that swap a card both end escalated and build neither twice"
```

---

### Task 2: Two milestones that wait on each other both end and the board run returns

**Files:**
- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (append after the test of Task 1)

**Interfaces:**
- Consumes: `counting(pauses: list[float]) -> Pause` and `BOARD_WAIT_POLLS` from Task 1; `a_board`, `milestone`, `run_board`, `statuses`, `recorded`, `playing`, `rechained`, `mint_run_id`, `NOW`, `BLOCKER_POLL_SECONDS`, `w.board_runs(replans=...)`, `w.replans(pause)` already in the file.
- Produces: nothing later tasks use.

- [ ] **Step 1: Append the test**

```python
def test_two_milestones_that_wait_on_each_other_both_end_and_the_board_run_returns():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pauses: list[float] = []
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m1))
    playing(w, calls={("Story 1 subtask 1", "implement"): lambda: rechained(w, "Story 1", "Story 2")})

    payload = run_board(w, w.board_runs(replans=w.replans(counting(pauses))))

    first, second = payload["milestones"]
    assert (payload["ok"], statuses(payload)) == (False, [(m1, "escalated"), (m2, "blocked")])
    assert pauses == [BLOCKER_POLL_SECONDS] * (BOARD_WAIT_POLLS - 1)
    assert first["detail"].startswith("StoryBlockedError: ")
    assert second == {"milestone_id": m2, "status": "blocked", "blocked_by": [m1]}
    assert recorded(w) == [mint_run_id(m1, NOW)]
```

Notes for the engineer:
- `Story 1` needs a second subtask (the `joined` line): the outside-blockers check judges only a story with a remaining subtask, so with the single seeded subtask the story is finished at the pick, no refusal comes and milestone 1 ends `done` (verified: the test fails without it).
- `rechained(w, "Story 1", "Story 2")` makes `Story 1` blocked by `Story 2`, a card of milestone 2: open and outside milestone 1. That change of `blocked_by` is drift seen at the engine's pick before Integrate; the replan preflight refuses it with `StoryBlockedError` on every read, since milestone 2 never starts.
- Do not pass `pause=` to `w.board_runs`: its default `endless` wakes the board loop only when milestone 1 ends, and then milestone 2 is set aside as `blocked`.

- [ ] **Step 2: Run the test**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k test_two_milestones_that_wait_on_each_other_both_end_and_the_board_run_returns`
Expected: PASS (1 passed). If it FAILS, stop: that is a defect of an earlier card. Report the test and what the failure shows; do not edit `unlit/` and do not weaken an assertion.

- [ ] **Step 3: Check that the test can fail (RED check, then revert)**

Temporarily change `"StoryBlockedError: "` to `"ClaimedError: "`, run the command of Step 2, and confirm it FAILS on that assertion; then put `"StoryBlockedError: "` back and run Step 2 again: PASS.

- [ ] **Step 4: Run the whole file and the checks**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py && uv run ruff check && uv run xarch check --strict`
Expected: every test of the file passes; ruff and xarch clean.

- [ ] **Step 5: Check the size**

Run: `git diff -M --numstat HEAD~1 -- tests/ unlit/` after the commit below (or `git diff -M --numstat` before it, plus Task 1's commit).
Expected: about 120-190 changed lines in `tests/modules/runs/application/services/test_board_run_service.py` over both tasks, nothing in `unlit/`. Above 300, name the count in the commit message; above 400, stop.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_board_run_service.py
git commit -m "test(runs): two milestones that wait on each other both end and the board run returns"
```

---

## Self-review

- Spec coverage: Test 1 set-up (two joins, `first`/`second`, `live_claim` spy, one `playing`, `max_concurrent=2`) and its six assertions are in Task 1, Step 2 (assertion 1 `ok`/statuses; 2 details; 3 `came`; 4 pauses; 5 sorted refusals; 6 implement counts and no repeats). Test 2 set-up and its four assertions are in Task 2, Step 1. The shared pause is the one helper `counting`. The stop conditions are in Global Constraints and in each run step.
- Placeholders: none; every code step carries its code.
- Type consistency: `counting(pauses: list[float]) -> Pause` defined in Task 1, used in Task 2; `BOARD_WAIT_POLLS` and `ClaimHolder` imported in Task 1.
- Review Focus: five lines, each pinned by an assertion of Task 1 or Task 2.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text cbad3cc0 -->
