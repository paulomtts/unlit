# 7.1 tests: a card moved between two running milestones — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin, over a real board run of two milestones, that a card moved from a running milestone to another running
milestone is built once, by the receiver, and that a `--card` run on a card a replan took is refused.

**Architecture:** Tests only. Two integration tests and one small claims reader are appended to
`tests/modules/runs/application/services/test_board_run_service.py`. The board run is wired as `bootstrap/` wires it
(`w.board_runs(...)`); the order between the two milestone runs is forced by `threading.Event`s set from scripted agent
phases, a scripted replan pause and a spy on `records.reclaim`. No file of `unlit/` changes.

**Tech Stack:** Python 3.13, pytest (`monkeypatch`), `asyncio`, `threading`, the wired program of
`tests/modules/runs/application/wired.py` and `milestone_program.py`.

**Spec:** `docs/superpowers/specs/7-1-tests-a-card-moved-dbb91ace.md` (copied in full below).

## Global Constraints

- Tests only: no file of `unlit/` changes. No edit of `tests/fakes/`, `wired.py`, `milestone_program.py`,
  `tests/architecture/`, `ruff.toml`, `tests/recordings/` or any existing assertion.
- No `#` comments in `tests/`; docstrings state the contract only.
- No wall-clock asserts and no sleeps; waits are `Event.wait(HANG_GUARD)` whose result is recorded and asserted.
- Over 400 changed lines (`git diff -M --numstat`, specs and plans not counted): stop.
- If a test fails, that is a defect of an earlier card: stop and report the test and what it shows. Do not edit
  `unlit/` and do not weaken an assertion.
- Inside a step run only `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py`
  (or `-k` the two names), `uv run ruff check` and `uv run xarch check --strict`. Never the whole suite; nothing in
  the background. Temporary files only through `tmp_path`/`tempfile`.
- Process safety: never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. The receiver's replan pause called a second time (the claim was still the sender's when the pause returned): pinned
   by `pauses == [BLOCKER_POLL_SECONDS]` in Task 1, with `freed` awaited inside the first pause.
2. `Story 2` not one chain after the move, so the refusal is the chain rule, not the claim: pinned in Task 1 by the
   exact refusal text `ClaimedError: card <id> is being driven by run <sender>; ...`.
3. A spy on `reclaim` that changes the swap: the spy in Task 1 calls the real `reclaim` first with the same arguments,
   lets its exception propagate, and only then reads the claims; the run still ends `done` for both milestones.
4. An exception raised by the `--card` run on a lane thread escaping the agent's play (the milestone's card would fail
   instead): Task 2's effect catches every `Exception` and records it; the test asserts its type, its `key` and its
   `run_id`, and that both milestones end `done`.
5. A refused `--card` run that still writes rows: pinned in Task 2 by `sorted(recorded(w))` being exactly the two
   milestone runs.

---

## The spec

### 7.1 tests: a card moved between two running milestones — design spec

Card: `dbb91ace-033c-4ab2-8c94-09fc8bf24d1a`, plan card 7.1, plan key `live-board-3/moved-card`.
Kind: behavior. Tests only; no file of `unlit/` changes.

#### Goal

Pin, over a real board run of two milestones, that a card moved from one running milestone (the *sender*) to another
running milestone (the *receiver*) is built once, by the receiver, and that no other run can take a card a replan
took.

#### Inherited constraints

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

#### File

- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (integration tier per
  `uv run xarch where`; the board run is wired as `bootstrap/` wires it, only edges faked). Append after the last test
  (line 1096). About 150–200 lines; stop above 400 changed lines.

No other file changes. `tests/fakes/`, `wired.py` and `milestone_program.py` are read and used, not edited.

#### The board both tests use

`a_board((1, ()), (2, ()))` of this file: `Milestone 1` (`Story 1`, `Story 1 subtask 1`) and `Milestone 2` (`Story 2`,
`Story 2 subtask 1`), no edge between them. The run is `run_board(w, w.board_runs(replans=...), max_concurrent=2)`, so
both milestone runs are live at once. The board loop's own pause (`board_runs(pause=...)`) is not scripted: no
milestone waits in the board loop, so the default `endless` is right. The sender's run id is
`mint_run_id(milestone(w, 1), NOW)`, the receiver's `mint_run_id(milestone(w, 2), NOW)`.

A small local reader of `run_claims` gives the run that holds a claim key now (or `None`), as
`test_replan_service.py`'s `claims` does at line 1156; the key of a card is `card_claim(card_id)`.

#### Test 1 — `test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver`

##### Set-up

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

##### Observable behavior to assert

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

#### Test 2 — `test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused`

##### Set-up

- From inside `Milestone 1`'s `("Story 1 subtask 1", "implement")` phase, two cards join
  `Story 1` as one chain: `Story 1 subtask 2` blocked by `Story 1 subtask 1`, and `Story 1 subtask 3` blocked by
  `Story 1 subtask 2`, with `joined(w, ..., prefix=a_prefix(milestone(w, 1)))` (Milestone 1 is the receiver of both).
  The same effect registers, on the playing agent (`w.fakes.launcher.agent.calls`, keyed by card id and phase), an
  effect for `(<Story 1 subtask 2's id>, "implement")`, since that card was not in `w.ids` when `playing` was called.
- That second effect, on the added card's lane thread, calls the synchronous
  `w.card_runs().run(<Story 1 subtask 3's id>, root=REPO, branch_prefix=<a prefix of its own>, base_branch="main",
  commands=VERIFIED)` and records the `ClaimedError` it raises (or that none was raised).
- The replans are the wired default: no pause is scripted, so a replan that waits fails the test (`unscripted`).

##### Observable behavior to assert

1. The card run was refused with `ClaimedError` whose `key == card_claim(<Story 1 subtask 3's id>)` and whose
   `run_id` is Milestone 1's run id: the claim exists only because the replan took the card (the card preflight
   claims `card:<id>` alone, `card_preflight_service.py:97`).
2. The refused card run wrote nothing: the runs the store holds events of are exactly the two milestone runs
   (`sorted(recorded(w))`).
3. The milestone run still built the card once: `statuses(payload) == [(m1, "done"), (m2, "done")]`,
   `phases(w).count(("Story 1 subtask 3", "implement")) == 1` and `w.statuses()["Story 1 subtask 3"] == "done"`.

#### Error paths and stop conditions

- If either test fails, that is a defect of an earlier card: stop and report the test and what it shows. Do not edit
  `unlit/` and do not weaken an assertion to make it pass.
- No new field, table, event kind, status, command or option; no edit of `tests/fakes/`, `wired.py`,
  `milestone_program.py`, `tests/architecture/`, `ruff.toml`, `tests/recordings/` or any existing assertion.
- Over 400 changed lines (`git diff -M --numstat`, specs and plans not counted): stop; the split is one test per card.

#### Out of scope

- The sender took the moved card before the move (A keeps the claim; B escalates after 30 reads and its resume
  refuses with `stack:`), design line 680: not tested here.
- Two runs that each receive a card of the other and both end `escalated` (design line 691): card 7.2.
- A card moved into a milestone not yet started (the board loop sets the receiver aside, design line 720): not here.
- `--story` runs refused on a replan-taken card, the escalation counts of `R-WAIT` (`BOARD_WAIT_POLLS`,
  `BOARD_WAIT_LIMIT`), pause and cancel during the wait: other cards.
- Any change of `unlit/`.

#### Tests list

| Test | Tier | Why this tier |
|---|---|---|
| `test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver` | integration (`tests/modules/runs/application/services/`) | The behavior lives between two milestone runs, the board loop, the replan, the claims store and the real board; only a whole wired board run shows it. |
| `test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused` | integration (same file) | The refusal comes from the card run's preflight reading claims a live replan swapped in a real store; it needs a live milestone run holding its lease. |

#### Gates (the verify step runs them)

`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Inside a step run only
`uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py` (or `-k` the two names) and the
two checks.

#### Review focus for the planner

1. The receiver's refused read reaching the pause *before* the sender sees drift: ordered by `moved` and `go`; a pause
   called a second time means the claim was still the sender's when the pause returned, which `freed` prevents.
2. `Story 2` must be one chain after the move, or the receiver's refusal is the chain rule, not the claim; assertion 4
   pins the text.
3. The spy on `reclaim` must call the real swap unchanged and only observe; it may be called by either run.
4. A `ClaimedError` raised on a lane thread must be caught in the effect, not let out of the agent's play, or the
   milestone's card would fail instead.
5. The claims reader runs on a lane thread and on the event loop; it opens its own connection
   (`w.app.run_store.connect()`) each call.

---

## File Structure

- Modify: `tests/modules/runs/application/services/test_board_run_service.py`
  - imports (lines 13–25): add `CallingAgent` and `written` from `milestone_program`, `moved` and `rechained` from
    `wired`;
  - append after the last test (`test_a_board_run_built_with_no_replans_leaves_a_card_added_inside_a_running_milestone`,
    ending at line 1096): the helper `holder_of`, Test 1 (Task 1), Test 2 (Task 2).

Names this plan uses that already exist (read, never edited):

- In the test file: `a_board`, `run_board`, `statuses`, `milestone`, `recorded`, `a_prefix`, `HANG_GUARD` (30.0),
  `VERIFIED` (`["uv run pytest"]`), and the imports `asyncio`, `threading`, `Sequence`, `pytest`, `NOW`, `REPO`,
  `CardSeed`, `Wired`, `card_claim`, `mint_run_id`, `BLOCKER_POLL_SECONDS`, `ClaimedError`, `joined`, `phases`,
  `playing`.
- `tests/modules/runs/application/services/milestone_program.py`: `CallingAgent` (its `calls` dict is keyed by
  `(card id, phase)` and is read at each launch), `playing(w, calls={(title, phase): call})` (installs a new
  `CallingAgent` on `w.fakes.launcher.agent`), `joined(w, *seeds, prefix=...)` (adds cards, puts their ids in `w.ids`,
  registers their worktrees under `prefix`), `phases(w)`, `written(w, *kinds)`.
- `tests/modules/runs/application/wired.py`: `moved(w, title, parent)`, `rechained(w, title, *blockers)`,
  `w.replans(pause)`, `w.board_runs(replans=...)`, `w.card_runs()`, `w.app.run_store.connect()`.
- `unlit/modules/runs/application/logic/refusal_text.py`: the refusal text of a `ClaimedError` is
  ``f"ClaimedError: {kind} {name} is being driven by run {run_id}; wait for it, or `unlit pause {run_id}`"`` with
  `kind`, `name` its key split on the first `:`.
- `unlit/modules/runs/application/services/replan_service.py:209`: a replan swaps claims with
  `self._records.reclaim(token, keys)`, looked up on the program's records object at each read, so a
  `monkeypatch.setattr(w.app.ports.runs.records, "reclaim", spy)` reaches it.

---

### Task 1: The claims reader and the moved card built once by the receiver

**Files:**
- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (imports at lines 13–25; append after
  line 1096)

**Interfaces:**
- Consumes: the existing names listed under File Structure.
- Produces: `holder_of(w: Wired, key: str) -> str | None` (module-level helper; Task 2 does not use it), and the
  imports `written`, `moved`, `rechained`.

- [ ] **Step 1: Add the imports**

Replace the two import statements at lines 13–25:

```python
from tests.modules.runs.application.services.milestone_program import joined, phases, playing
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    endless,
    events,
    marked,
    wired,
)
```

with:

```python
from tests.modules.runs.application.services.milestone_program import joined, phases, playing, written
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    endless,
    events,
    marked,
    moved,
    rechained,
    wired,
)
```

`CallingAgent` is added in Task 2 Step 1, where it is first used; adding it now would make ruff report it unused
(F401).

- [ ] **Step 2: Write the claims reader and Test 1**

Append at the end of the file (after line 1096, two blank lines before each top-level definition):

```python


def holder_of(w: Wired, key: str) -> str | None:
    """The run whose claim `key` the store of `w` holds now, or `None` when no run claims it; each call opens its own
    connection, so it may be called from a lane's thread and from the event loop."""
    with w.app.run_store.connect() as connection:
        row = connection.execute("SELECT run_id FROM run_claims WHERE key = ?", (key,)).fetchone()
    return None if row is None else row["run_id"]


def test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver(monkeypatch):
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    sender, receiver = mint_run_id(m1, NOW), mint_run_id(m2, NOW)
    joined(w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]), prefix=a_prefix(m2))
    card = w.ids["Story 1 subtask 2"]
    key = card_claim(card)
    move_made, go, freed = threading.Event(), threading.Event(), threading.Event()
    came: dict[str, bool] = {}
    seen: dict[str, object] = {}
    pauses: list[float] = []

    def move() -> None:
        moved(w, "Story 1 subtask 2", "Story 2")
        rechained(w, "Story 1 subtask 2", "Story 2 subtask 1")
        move_made.set()
        came["go"] = go.wait(HANG_GUARD)

    def after_the_move() -> None:
        came["moved"] = move_made.wait(HANG_GUARD)

    def build() -> None:
        seen["building"] = holder_of(w, key)

    playing(w, calls={
        ("Story 1 subtask 1", "implement"): move,
        ("Story 2 subtask 1", "implement"): after_the_move,
        ("Story 1 subtask 2", "implement"): build,
    })
    records = w.app.ports.runs.records
    real = records.reclaim

    def reclaim(token: str, claims: Sequence[str]) -> None:
        real(token, claims)
        if holder_of(w, key) != sender:
            freed.set()

    monkeypatch.setattr(records, "reclaim", reclaim)

    async def pause(seconds: float) -> None:
        pauses.append(seconds)
        if len(pauses) > 1:
            return
        seen["refused"] = holder_of(w, key)
        seen["launched"] = [phase for title, phase in phases(w) if title == "Story 1 subtask 2"]
        go.set()
        came["freed"] = await asyncio.to_thread(freed.wait, HANG_GUARD)

    payload = run_board(w, w.board_runs(replans=w.replans(pause)), max_concurrent=2)

    refusals = [each["text"] for each in written(w, "warning") if each.get("code") == "board_change_refused"]
    assert (payload["ok"], statuses(payload)) == (True, [(m1, "done"), (m2, "done")])
    assert (came, pauses) == ({"moved": True, "go": True, "freed": True}, [BLOCKER_POLL_SECONDS])
    assert refusals == [
        f"ClaimedError: card {card} is being driven by run {sender}; wait for it, or `unlit pause {sender}`",
    ]
    assert seen == {"refused": sender, "launched": [], "building": receiver}
    assert (phases(w).count(("Story 1 subtask 2", "implement")), w.statuses()["Story 1 subtask 2"]) == (1, "done")
```

What each part pins (for the reviewer; do not put this in the file):

- `came["moved"]`: the receiver's card in hand ended, and so the receiver planned again, only after the move.
- `came["go"]`: the sender's card in hand ended only after the receiver's refused read reached the pause, so the
  receiver was refused while the sender still held the moved card's claim.
- `came["freed"]` with `pauses == [BLOCKER_POLL_SECONDS]`: the sender's replan released the claim before the pause
  returned, so the receiver's next read took the card at once and never paused again.
- `refusals`: exactly one `board_change_refused` warning, naming the card and the sender (a chain-rule refusal would be
  a `CardShapeError` text instead).
- `seen["refused"] == sender`, `seen["launched"] == []`: at the refusal the sender held the key and no phase of the
  moved card had started.
- `seen["building"] == receiver` and the count of 1: the receiver built it, once.

- [ ] **Step 3: Run Test 1**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k test_a_card_moved_from_one_running_milestone_to_the_other_is_built_once_by_the_receiver`
Expected: `1 passed`. The behavior is built by earlier cards (4.17 replans, the claims swap); this card only pins it.
If it fails, stop: do not edit `unlit/` and do not weaken an assertion; report the test and the assertion's diff (for
example a second pause, a refusal text that is a `CardShapeError`, or `building` naming the sender).

- [ ] **Step 4: Prove the test can fail**

Temporarily change `w.board_runs(replans=w.replans(pause))` in the test to `w.board_runs(replans=None)` and run the
command of Step 3 again.
Expected: FAIL on one of the assertions (with no replan neither run plans again: the receiver is never refused, so
`pauses == []` and `came` lacks `freed`; the sender's `go.wait` waits out `HANG_GUARD`, so this run takes about 30
seconds). Then restore `w.board_runs(replans=w.replans(pause))` exactly and run Step 3 once more:
`1 passed`.

- [ ] **Step 5: Lint and architecture checks**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both report no error. Fix only the new lines (import order, line length 140) if they report one.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_board_run_service.py
git commit -m "test(runs): a card moved between two running milestones is built once, by the receiver"
```

---

### Task 2: A `--card` run on a card a replan took is refused

**Files:**
- Modify: `tests/modules/runs/application/services/test_board_run_service.py` (the first import line; append after
  Task 1's test)

**Interfaces:**
- Consumes: from Task 1, the imports `written`, `moved`, `rechained` (already present); existing `CardSeed`, `joined`,
  `playing`, `phases`, `run_board`, `statuses`, `recorded`, `milestone`, `a_prefix`, `card_claim`, `mint_run_id`,
  `ClaimedError`, `REPO`, `NOW`, `VERIFIED`; `w.card_runs().run(card_id, *, root, branch_prefix, base_branch,
  commands)`, which raises `ClaimedError` (attributes `key: str`, `run_id: str`) from its preflight when a live run
  claims `card:<card_id>`, before anything is written.
- Produces: nothing later tasks use.

- [ ] **Step 1: Import `CallingAgent`**

Replace the first import line:

```python
from tests.modules.runs.application.services.milestone_program import joined, phases, playing, written
```

with:

```python
from tests.modules.runs.application.services.milestone_program import CallingAgent, joined, phases, playing, written
```

- [ ] **Step 2: Write Test 2**

Append at the end of the file, two blank lines after Task 1's test:

```python


def test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    answers: list[Exception | None] = []

    def card_run() -> None:
        try:
            w.card_runs().run(
                w.ids["Story 1 subtask 3"], root=REPO, branch_prefix="pcard", base_branch="main", commands=VERIFIED,
            )
        except Exception as error:
            answers.append(error)
        else:
            answers.append(None)

    def join() -> None:
        joined(
            w,
            CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
            CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"]),
            prefix=a_prefix(m1),
        )
        agent.calls[(w.ids["Story 1 subtask 2"], "implement")] = card_run

    playing(w, calls={("Story 1 subtask 1", "implement"): join})
    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)

    payload = run_board(w)

    [answer] = answers
    assert isinstance(answer, ClaimedError)
    assert (answer.key, answer.run_id) == (card_claim(w.ids["Story 1 subtask 3"]), mint_run_id(m1, NOW))
    assert sorted(recorded(w)) == sorted(mint_run_id(each, NOW) for each in (m1, m2))
    assert (
        statuses(payload), phases(w).count(("Story 1 subtask 3", "implement")), w.statuses()["Story 1 subtask 3"],
    ) == ([(m1, "done"), (m2, "done")], 1, "done")
```

Notes for the engineer (not for the file):

- `agent` is read by `join` only when `join` runs, during the board run, after the assignment below `playing`.
- `except Exception` is deliberate: an exception that left the agent's play would fail the milestone's card instead of
  showing here; the assertions name what was raised.
- The replans are the wired default (`run_board(w)` builds `w.board_runs()`, whose replan pauses with `unscripted`), so
  a replan that waits fails the test with the last refusal's text.
- `card:<Story 1 subtask 3>` is claimed only because Milestone 1's replan took the card: the card preflight claims
  `card:<id>` alone (`unlit/modules/runs/application/services/card_preflight_service.py:97`).

- [ ] **Step 3: Run Test 2**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k test_a_card_run_on_a_card_a_milestone_took_in_a_replan_is_refused`
Expected: `1 passed`. If it fails, stop: do not edit `unlit/` and do not weaken an assertion; report the test and the
assertion's diff.

- [ ] **Step 4: Prove the test can fail**

Temporarily change `payload = run_board(w)` to `payload = run_board(w, w.board_runs(replans=None))` and run the
command of Step 3.
Expected: FAIL (with no replan Milestone 1 never takes the added cards, so `card_run` is never called and
`[answer] = answers` raises `ValueError: not enough values to unpack`). Restore `payload = run_board(w)` exactly and run
Step 3 once more: `1 passed`.

- [ ] **Step 5: Run the file, lint and architecture checks**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py`
Expected: every test passes.
Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both report no error.
Run: `git diff -M --numstat dev...HEAD -- tests unlit` (or against the card's base branch) and check the changed lines
stay well under 400 (about 120 are expected) and that no file of `unlit/` is listed.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_board_run_service.py
git commit -m "test(runs): a card run on a card a milestone took in a replan is refused"
```

---

## Self-review against the spec

- Test 1 set-up: join under the receiver's prefix before the run; move and rechain from the sender's
  `("Story 1 subtask 1", "implement")`, then `moved` set and `go` awaited; receiver's `("Story 2 subtask 1",
  "implement")` awaits `moved`; scripted pause appends seconds, records holder and launched phases, sets `go`, awaits
  `freed` via `asyncio.to_thread`; `reclaim` spy via `monkeypatch` calls the real swap then sets `freed` once the key
  is no longer the sender's; the moved card's implement records the holder; one `playing` after the join — Task 1
  Step 2.
- Test 1 assertions 1–7 — Task 1 Step 2 (assertion 4 tightened from "starts with" to the whole text `refusal_text`
  builds, which starts with the spec's prefix).
- Test 2 set-up and assertions 1–3 — Task 2 Step 2.
- Error paths (stop on failure, no `unlit/` edit, 400-line stop) — Global Constraints and Steps 3/5.
- Out of scope items are not touched.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 25c56166 -->
