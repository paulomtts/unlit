# 4.7 runs: a held card is one refusal however old its holder's heartbeat is — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A replan waiting on a card another run holds (or on a card outside the milestone) ends `PlanRefused` after 30 reads, told once, because the refusal text of a `ClaimedError` no longer carries the holder's pid, host and heartbeat age.

**Architecture:** A new pure function `refusal_text(error)` in `unlit/modules/runs/application/logic/refusal_text.py` builds the stable text (for a `ClaimedError` from its `key` and `run_id` only; for anything else `<type name>: <str>`). `ReplanService.replan` uses it at the one place it builds a refused read's text; everything downstream (told set, in-a-row count, notice, comment, `PlanRefused`) is unchanged.

**Tech Stack:** Python 3, pytest (unit tier for the logic, wired service tier for the service), sqlite run store, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-7-runs-a-held-card-is-2be524c4.md` (prepended below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code wired as `bootstrap/` wires it, only edges faked; nothing is added to `tests/fakes/`; no test sleeps or asserts on the wall clock.
- Temporary files only through `tempfile` or `tmp_path`.
- `unlit/modules/runs/domain/errors.py`, `tests/modules/runs/application/wired.py` and `tests/fakes/` are not edited.
- `BOARD_WAIT_POLLS` (30) and `BOARD_WAIT_LIMIT` (240) stay as they are; no change to `replan_comments.py`.
- No new field, table, column, migration, event kind, run status, command, option or exit code; no `pyproject.toml` or `uv.lock` change.
- In a step run only `uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py tests/modules/runs/application/services/test_replan_service.py`, `uv run ruff check` and `uv run xarch check --strict`; never the whole suite.
- Size: stop and say where it would split if `git diff -M --numstat` exceeds 400 changed lines (specs and plans not counted); aim at about 210.
- Stop condition: if a refusal other than `ClaimedError` is shown to change between two reads of an unchanged board, stop and say it would split into a card that gives that error its own stable text.

## Review Focus

1. A `ClaimedError` whose key's name holds a further `:` or `/` (a branch claim like `branch:lb3/a:b`) — the text keeps everything after the first `:`. Pinned by the `a_held_branch` row in Task 1.
2. A `ClaimedError` subclass — its own type name leads the text, and the stable form is still used (no pid/host/age). Pinned by `a_subclass_keeps_its_name` in Task 1.
3. Two holders differing only in pid, host or heartbeat give one text (a holder that restarted on another host is the same refusal). Pinned by `two_holders_of_one_run_give_one_text` in Task 1.
4. The holder's heartbeat age changing between reads while the replan waits — one notice, one comment, 30 reads, `PlanRefused`. Pinned by `test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal` in Task 2.
5. A story blocked by an outside card nobody runs — the wait ends after 30 reads rather than running to `BOARD_WAIT_LIMIT`. Pinned by `test_a_story_blocked_from_outside_by_a_card_nobody_runs_answers_refused_after_thirty_reads` in Task 2.

---

## The spec

# 4.7 runs: a held card is one refusal however old its holder's heartbeat is — design spec

Card `2be524c4`, plan card 4.7 (`Plan-Key: live-board-3/refusal-text`). It comes after 4.6b (`17baa41b`, on this
branch as `f5cc2370`), which made a board, a repository or a store that refuses a read a refused read.

**Goal.** Waiting for a card another run holds, or for a card outside the milestone, ends after 30 reads like any
other wait. Today the text of a `ClaimedError` carries the holder's heartbeat age, which changes between two reads, so
the count of refused reads in a row starts again at every read and every read can post one more comment.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec` (read with
`git show docs/live-board-3-spec:<path>`). Where they differ from the card, the card is right.

- Design D4, lines 362-366: `BLOCKER_POLL_SECONDS` (60 s) between reads; `BOARD_WAIT_POLLS = 30` reads with the same
  refusal; the count starts again when the refusal changes; `BOARD_WAIT_LIMIT = 240`. "Two refusals are the same when
  `refusal_text` gives the same text: `<error type name>: <message>`, and for a `ClaimedError` the message without the
  holder's pid, host and heartbeat age, which change between two reads." This card builds `refusal_text`.
- Design D4, lines 368-371: the list of refused errors. Unchanged by this card.
- Design D9, lines 408-412: "A card another run holds is a refusal like any other; nothing is parked. The whole run
  starts nothing, the comment names the card and the holder, and after 30 reads the run ends `escalated`."
- Design requirement `R-WAIT`, line 223: the reason is recorded and commented once per distinct refusal; after
  `BOARD_WAIT_POLLS` reads with the same refusal the run ends `escalated`.
- Plan card 4.7: the function, its text, the test names and the stop condition.
- Plan, Rules for every card (from line 45): tests run real code wired as `bootstrap/` wires it, only edges faked,
  nothing added to `tests/fakes/`; no test sleeps or asserts on the wall clock.
- `CLAUDE.md` and `AGENTS.md`: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; temporary
  files only through `tempfile` or `tmp_path`; `uv run xarch where <path>` before a new file.

## Files

- `unlit/modules/runs/application/logic/refusal_text.py` (new; `xarch where` places it in `application/logic`: pure
  functions, no clock, no I/O, imports from the runs domain only; its test is
  `tests/modules/runs/application/logic/test_refusal_text.py`, unit tier)
- `unlit/modules/runs/application/services/replan_service.py` (change)
- `tests/modules/runs/application/logic/test_refusal_text.py` (new)
- `tests/modules/runs/application/services/test_replan_service.py` (three new tests and small local helpers)

No other file changes. `unlit/modules/runs/domain/errors.py`, `tests/modules/runs/application/wired.py` and
`tests/fakes/` are not edited.

## Behaviour

### `refusal_text(error: Exception) -> str`

In `unlit/modules/runs/application/logic/refusal_text.py`. Pure: it reads nothing, writes nothing, never raises for
an exception it is given.

- For any error that is not a `ClaimedError` (of `unlit.modules.runs.domain.errors`), the answer is exactly
  `f"{type(error).__name__}: {error}"`, the text `replan` makes today.
- For a `ClaimedError` (or a subclass), with `kind, _, name = error.key.partition(":")`, the answer is exactly
  ``f"{type(error).__name__}: {kind} {name} is being driven by run {error.run_id}; wait for it, or `unlit pause {error.run_id}`"``.
  For a `ClaimedError` itself that starts `ClaimedError: `. It is built from the error's `key` and `run_id`, never by
  cutting or searching `str(error)`. A key whose name holds a further `:` or a `/` keeps it all after the first `:`
  (for example `branch:lb3/a:b` gives `branch lb3/a:b`).
- Two `ClaimedError`s of one holder (same key, run id, pid, host, heartbeat) built at two different `now` values give
  one text, though their `str` differ. Two holders that differ only in pid, host or heartbeat give one text too.
- The answer never holds the holder's pid, host or heartbeat age.

The docstring states this contract.

### `ReplanService.replan`

`replan` keeps its signature. At the one place a refused read's text is made (today
`text = f"{type(error).__name__}: {error}"` in the `except _REFUSED as error` branch), the text is
`refusal_text(error)`. That one text then feeds everything the call does with a refusal, unchanged otherwise:

- the told set (a text is told once per call),
- the comparison with the last text and the count of refused reads in a row,
- the `board_change_refused` notice's `text`,
- the `detail` of the `compose_board_refused` comment (and so its comment key),
- the answer `PlanRefused(text)`.

So a card held by a live other run whose heartbeat age changes from read to read is one refusal: told once (one
notice, one comment), counted 1, 2, … 30 in a row, and the 30th read answers `PlanRefused` with no pause after it.
A different holder run or a different held key is a different text, and the count starts again as for any changed
refusal.

The `replan` docstring's sentence "its text is `<error type name>: <message>`" becomes: its text is
`refusal_text(error)`: `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid,
host and heartbeat age. No other docstring changes contract; `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT` stay as they
are.

### Error paths

Nothing new. Any exception that is not in `_REFUSED` still propagates unchanged; `refusal_text` is called only for a
refused read.

## Tests

### `tests/modules/runs/application/logic/test_refusal_text.py` (unit tier)

Unit tier because `refusal_text` is a pure function of an exception: no store, no board, no clock beyond the `now`
handed to `ClaimedError`. One table test, parametrized with these ids, in the style of
`tests/modules/runs/application/logic/test_replan_comments.py`. `ClaimHolder` comes from
`unlit.modules.runs.domain.claims`, `NOW` from `tests.fakes.edges`.

| id | input | expected |
|---|---|---|
| `a_shape_error` | `CardShapeError("card shape: not one chain")` | `"CardShapeError: card shape: not one chain"` |
| `a_held_card` | `ClaimedError(ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - 12 s), NOW)` | ``"ClaimedError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`"`` |
| `a_held_branch` | `ClaimedError(ClaimHolder("branch:lb3/a:b", "r9", 4242, "elsewhere", NOW), NOW)` | ``"ClaimedError: branch lb3/a:b is being driven by run r9; wait for it, or `unlit pause r9`"`` |
| `two_ages_of_one_holder_give_one_text` | one holder, `ClaimedError(holder, NOW + 3 s)` and `ClaimedError(holder, NOW + 25 s)` | the two `refusal_text` equal, and the two `str` differ |

The last row may be its own small test if a table row cannot hold two errors; its name keeps the id.

### `tests/modules/runs/application/services/test_replan_service.py` (service tier, wired)

Service tier because the behaviour is what the real `ReplanService` does over the real resume preflight, the real
store and the real board, wired as `bootstrap/` wires them; only the clock, the pause and the process edge are fakes.
Each test holds a fresh run of `two_stories()` with `w.engine().recorded(pre)` and calls `replan_of(w, pre,
pause=pauses)` with a `Pauses` script; nothing sleeps, nothing reads the wall clock.

The other run's hold is two rows written straight into `w`'s store: `a_lease_row(w, LeaseHolder(OTHER, os.getpid(),
HERE, heartbeat))` of `tests/modules/runs/application/wired.py` writes its lease under the token `their-token`, and a
helper local to `test_replan_service.py` writes beside it the `run_claims` row `(project_id, key, run_id, token,
claimed_at)` = (the project of `w.repository`, `card:<id of a1>`, `OTHER`, `their-token`, the clock's time) through
`w.app.run_store.connect()`, committed. `OTHER` is a run id other than the held run's. The held card is a subtask the
resume preflight would claim (`a1`), so the resume preflight raises `ClaimedError` for it. The heartbeat is always
less than `LEASE_STALE_SECONDS` (30 s) before the fake clock's time, so the holder stays live.

1. `test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal` — the hold is written inside the held run;
   the scripted pause, at every pause, advances `w.fakes.clock` by 60 s and writes the lease row again with a
   heartbeat a different number of seconds before the new time (each under 30 s, for example cycling 3, 11, 19,
   27 s), so two reads see two heartbeat ages. Asserts: the answer is `PlanRefused` of
   ``"ClaimedError: card <a1 id> is being driven by run <OTHER>; wait for it, or `unlit pause <OTHER>`"``;
   `pauses.seconds == [60.0] * 29` (thirty reads); exactly one `board_change_refused` notice with that text
   (`refusal_notices(w)`); exactly one refused comment, equal to `refused_body(w, pre, text)` (`refused_comments(w)`).
   It also shows, inside the run, that two direct resume preflights at two heartbeat ages raise `ClaimedError`s whose
   `str` differ, so the test would fail with the old text.
2. `test_a_held_card_never_freed_answers_refused_after_thirty_reads_naming_the_card_and_the_run` — the hold is written
   once, with a heartbeat 12 s before the clock's time, and never changed; the pause is a plain `Pauses()` that does
   not move the clock, so the holder stays live. Asserts: the answer is `PlanRefused(text)` where `text` contains the id of `a1` and `OTHER`, and
   equals `refusal_text` of the `ClaimedError` a direct resume preflight raises; `pauses.seconds == [60.0] * 29`;
   no `board_replan` notice (`replan_notices(w) == []`).
3. `test_a_story_blocked_from_outside_by_a_card_nobody_runs_answers_refused_after_thirty_reads` — inside the held run
   a card outside the milestone `M` is added (open, no run claims it) and story `B` is made blocked by it
   (`added`, `rechained` of `wired.py`). The resume preflight raises `StoryBlockedError`. Asserts: the answer is
   `PlanRefused(text)` with `text` equal to `refusal_text` of the `StoryBlockedError` a direct resume preflight
   raises (it starts `StoryBlockedError: ` and names `B` and the outside card); `pauses.seconds == [60.0] * 29`; one
   notice and one comment.

The existing tests of `test_replan_service.py` stay as they are and keep passing; in particular
`test_each_refusal_of_the_board_is_waited_for` still raises a `ClaimedError` and is waited for.

## Stop condition

Stop, and say so, if a refusal other than `ClaimedError` holds something that changes between two reads of an
unchanged board. Exploration found none: `CensusOrderError`, `DependencyCycleError`, `CardShapeError` and
`StoryBlockedError` are built from ids and titles; `NotResumableError` from the run id and card ids; `ClaimedError` is
the only refusal built with the clock (`board_preflight_service.py` and `milestone_preflight_service.py:171`). The
messages of `BoardError`, `WorkflowStepError` and `RecordsRefusedError` come from adapters; if a test shows one of them
changing between two reads, stop, and say it would split into a card that gives that error its own stable text.

Size: stop and say where it would split if `git diff -M --numstat` exceeds 400 changed lines (specs and plans not
counted); aim at about 210.

## Out of scope

- Moving this run's own claims during a replan (card 4.8).
- Any change to `ClaimedError` or its message (`domain/errors.py` is not edited); `unlit` commands still show the full
  message with pid, host and heartbeat age wherever they show it today.
- New refused errors (`BoardLockError` of D4 belongs to the step that prepares the next round, a sibling card), the
  limits `BOARD_WAIT_POLLS` / `BOARD_WAIT_LIMIT`, the comment's wording (`replan_comments.py`), the escalation of the
  run after `PlanRefused` (the milestone driver's cards).
- Parking: the run does not go on with other stories while a card is held (D9, rejected alternative).
- Nothing stored changes shape: no new field, table, column, migration, event kind, run status, command, option or
  exit code. No `pyproject.toml` or `uv.lock` change.

## Hand-off to the planner

Plan in the writing-plans format. Two tasks are natural: (1) `refusal_text` with its table test; (2) `replan` uses it,
its docstring, and the three service tests. Task 2 consumes `refusal_text(error: Exception) -> str` from
`unlit.modules.runs.application.logic.refusal_text`. In a step run only
`uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py tests/modules/runs/application/services/test_replan_service.py`,
`uv run ruff check` and `uv run xarch check --strict`; never the whole suite. `xarch` guards to mind:
`dead-code.untested` (the new file is reached by its test), `no-duplicates` (the claim-row helper must not repeat
`a_lease_row`'s statements four times over; keep it short or share the project lookup inside the test file),
`private-imports`.

---

## File structure

- Create `unlit/modules/runs/application/logic/refusal_text.py` — the pure function `refusal_text(error: Exception) -> str` (logic layer: no clock, no I/O, imports from the runs domain only).
- Create `tests/modules/runs/application/logic/test_refusal_text.py` — its unit-tier table test.
- Modify `unlit/modules/runs/application/services/replan_service.py` — import `refusal_text`, use it in the `except _REFUSED as error` branch, one docstring sentence.
- Modify `tests/modules/runs/application/services/test_replan_service.py` — three new tests and small local helpers.

Before creating the new source file, confirm its place: `uv run xarch where unlit/modules/runs/application/logic/refusal_text.py` (expected: `application/logic`, pure functions).

---

### Task 1: `refusal_text`

**Files:**
- Create: `unlit/modules/runs/application/logic/refusal_text.py`
- Test: `tests/modules/runs/application/logic/test_refusal_text.py`

**Interfaces:**
- Consumes: `ClaimedError(holder: ClaimHolder, now: datetime)` from `unlit.modules.runs.domain.errors` (attributes `key: str`, `run_id: str`); `ClaimHolder(key, run_id, pid, host, heartbeat_at)` from `unlit.modules.runs.domain.claims`. `NOW` is a module constant of the test file, `datetime(2026, 1, 1, tzinfo=UTC)`: the `xarch` guard of the unit tier refuses an import of `tests.fakes.edges` there.
- Produces: `refusal_text(error: Exception) -> str` in `unlit.modules.runs.application.logic.refusal_text`.

- [ ] **Step 1: Confirm the file's place**

Run: `uv run xarch where unlit/modules/runs/application/logic/refusal_text.py`
Expected: it names the `application/logic` layer of the `runs` module (pure functions, no clock, no I/O).

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/application/logic/test_refusal_text.py`:

```python
from datetime import UTC, datetime, timedelta

import pytest

from unlit.modules.runs.application.logic.refusal_text import refusal_text
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import CardShapeError, ClaimedError

NOW = datetime(2026, 1, 1, tzinfo=UTC)
HELD = "ClaimedError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`"


class ClaimedAgainError(ClaimedError):
    """A subclass of `ClaimedError`, only to show its own name leads the text."""


def a_shape_error():
    return refusal_text(CardShapeError("card shape: not one chain")), "CardShapeError: card shape: not one chain"


def a_held_card():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    return refusal_text(ClaimedError(holder, NOW)), HELD


def a_held_branch():
    holder = ClaimHolder("branch:lb3/a:b", "r9", 4242, "elsewhere", NOW)
    return (
        refusal_text(ClaimedError(holder, NOW)),
        "ClaimedError: branch lb3/a:b is being driven by run r9; wait for it, or `unlit pause r9`",
    )


def two_ages_of_one_holder_give_one_text():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW)
    young, old = ClaimedError(holder, NOW + timedelta(seconds=3)), ClaimedError(holder, NOW + timedelta(seconds=25))
    return (refusal_text(young) == refusal_text(old), str(young) != str(old)), (True, True)


def two_holders_of_one_run_give_one_text():
    here = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW)
    there = ClaimHolder("card:c1", "r9", 7, "another-box", NOW - timedelta(seconds=20))
    return (refusal_text(ClaimedError(here, NOW)), refusal_text(ClaimedError(there, NOW))), (HELD, HELD)


def a_subclass_keeps_its_name():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    return (
        refusal_text(ClaimedAgainError(holder, NOW)),
        "ClaimedAgainError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`",
    )


def never_the_pid_host_or_age():
    holder = ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - timedelta(seconds=12))
    text = refusal_text(ClaimedError(holder, NOW))
    return ("4242" in text, "elsewhere" in text, "12s" in text, "heartbeat" in text), (False, False, False, False)


@pytest.mark.parametrize("case", [
    pytest.param(a_shape_error, id="a_shape_error"),
    pytest.param(a_held_card, id="a_held_card"),
    pytest.param(a_held_branch, id="a_held_branch"),
    pytest.param(two_ages_of_one_holder_give_one_text, id="two_ages_of_one_holder_give_one_text"),
    pytest.param(two_holders_of_one_run_give_one_text, id="two_holders_of_one_run_give_one_text"),
    pytest.param(a_subclass_keeps_its_name, id="a_subclass_keeps_its_name"),
    pytest.param(never_the_pid_host_or_age, id="never_the_pid_host_or_age"),
])
def test_refusal_text(case):
    observed, expected = case()

    assert observed == expected
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py`
Expected: collection ERROR with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.refusal_text'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/refusal_text.py`:

```python
from unlit.modules.runs.domain.errors import ClaimedError


def refusal_text(error: Exception) -> str:
    """The text of the refused read `error`, the same for two reads that met the same refusal.

    For a `ClaimedError`, or a subclass, with `kind` and `name` its `key` split on the first `:`, it is
    `<error type name>: <kind> <name> is being driven by run <run_id>; wait for it, or `unlit pause <run_id>``,
    built from `key` and `run_id` alone: it never holds the holder's pid, host or heartbeat age. For any other error
    it is `<error type name>: <str(error)>`. Reads and writes nothing.
    """
    if isinstance(error, ClaimedError):
        kind, _, name = error.key.partition(":")
        return (
            f"{type(error).__name__}: {kind} {name} is being driven by run {error.run_id}; wait for it, or"
            f" `unlit pause {error.run_id}`"
        )
    return f"{type(error).__name__}: {error}"
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py`
Expected: `7 passed`.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. (`dead-code.untested` is satisfied: the test reaches the new file.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/refusal_text.py tests/modules/runs/application/logic/test_refusal_text.py
git commit -m "feat(runs): a refusal's text leaves out the holder's pid, host and heartbeat age"
```

---

### Task 2: `replan` tells a held card once and gives up after 30 reads

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (imports near line 10; docstring paragraph starting "A read is refused when" near lines 122-126; the line `text = f"{type(error).__name__}: {error}"` near line 149)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (imports at the top; new helpers and tests appended at the end of the file)

**Interfaces:**
- Consumes: `refusal_text(error: Exception) -> str` from `unlit.modules.runs.application.logic.refusal_text` (Task 1). From `tests/modules/runs/application/wired.py` (not edited): `a_lease_row(w: Wired, holder: LeaseHolder) -> None` (writes `run_leases` under token `their-token`, committed), `added`, `rechained`, `CardSeed`, `Wired`. From `tests.fakes.edges`: `HERE` (`"this-host"`; `wired` marks `os.getpid()` alive on it). `LeaseHolder(run_id, pid, host, heartbeat_at)` from `unlit.modules.runs.domain.claims`. `card_claim(card_id) -> "card:<id>"` (already imported in the test file). Existing helpers of `test_replan_service.py`: `fresh`, `resume_of`, `replan_of`, `Pauses`, `refusal_notices`, `refused_comments`, `refused_body`, `replan_notices`, `told`.
- Produces: nothing other tasks use.

Background the engineer needs:
- `replan` reads the preflight only when the board changed since the watch's stamp; on an unchanged board its first read answers `pre` itself, with no refusal. So tests 1 and 2 first add a card with `with_a3(w)` (the helper of this file) inside the held run, before the hold is written. Without it both tests fail with a `MilestonePreflight` answer and no pause.
- `w.engine().recorded(pre)` holds the fresh run of `pre` under its own lease with its own claims (`card:<a1>` among them). The resume preflight (`resume_of`) raises `ClaimedError` when another run's *live* lease claims one of the run's keys. A lease is live when its heartbeat is at most `LEASE_STALE_SECONDS` (30 s) before the store clock (`w.fakes.clock`) and, for host `HERE`, its pid is alive (`os.getpid()` is).
- `run_claims` is keyed by `(project_id, key)`, so writing `OTHER`'s claim of `card:<a1>` inside the held run must be `INSERT OR REPLACE` (it replaces the held run's own row for that key). The helper below copies the project id from `OTHER`'s `run_leases` row, so it does not repeat `a_lease_row`'s project lookup (`xarch` `no-duplicates`).
- Writes to the store by the held run are fenced by its lease token, not by its heartbeat, so moving the fake clock forward is safe.

- [ ] **Step 1: Add the imports and helpers to the test file**

In `tests/modules/runs/application/services/test_replan_service.py`, change the top imports:

Replace
```python
import asyncio
import contextlib
import re
import sqlite3
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any
```
with
```python
import asyncio
import contextlib
import os
import re
import sqlite3
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any
```

Replace
```python
from tests.fakes.edges import NOW, REPO
```
with
```python
from tests.fakes.edges import HERE, NOW, REPO
```

In the `from tests.modules.runs.application.wired import (...)` block, add `a_lease_row,` so the block reads:
```python
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    a_lease_row,
    added,
    deleted,
    events,
    marked,
    moved,
    rechained,
    to_completion,
    unscripted,
)
```

After the line `from unlit.modules.runs.application.logic.claim_keys import card_claim` add:
```python
from unlit.modules.runs.application.logic.refusal_text import refusal_text
```

Replace
```python
from unlit.modules.runs.domain.claims import ClaimHolder
```
with
```python
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
```

Append at the end of the file:
```python
OTHER = "the-other-run"
"""A run other than the held one, whose live lease holds `a1` in the held-card tests."""
AGES = (3, 11, 19, 27)
"""Heartbeat ages, in seconds, each under `LEASE_STALE_SECONDS`, that `aged` cycles through."""


def held_by_other(w: Wired, age: float) -> None:
    """`OTHER`'s lease, of this process on `HERE`, beating `age` seconds before the time `w`'s clock reads, and beside
    it `OTHER`'s claim of `a1`, claimed at that time, written straight into the store."""
    now = w.fakes.clock.now()
    a_lease_row(w, LeaseHolder(OTHER, os.getpid(), HERE, now - timedelta(seconds=age)))
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT OR REPLACE INTO run_claims (project_id, key, run_id, token, claimed_at)"
            " SELECT project_id, ?, run_id, token, ? FROM run_leases WHERE run_id = ?",
            (card_claim(w.ids["a1"]), now.isoformat(), OTHER),
        )
        connection.commit()


def aged(w: Wired, number: int) -> None:
    """The step of the `number`-th pause: `w`'s clock moves 60 s on and `OTHER`'s hold is written again, its heartbeat
    the `number`-th age of `AGES`, cycling, before the new time."""
    w.fakes.clock.advance(60)
    held_by_other(w, AGES[number % len(AGES)])


def held_text(w: Wired) -> str:
    """The refusal text of `a1` held by `OTHER`."""
    return f"ClaimedError: card {w.ids['a1']} is being driven by run {OTHER}; wait for it, or `unlit pause {OTHER}`"


def blocked_from_outside(w: Wired) -> Wired:
    """`w` with `X`, an open card outside `M` that no run claims, added and made the only blocker of the story `B`.
    Answers `w` with `X` among its ids."""
    grown = replace(w, ids={**w.ids, **added(w, [CardSeed("X")])})
    rechained(grown, "B", "X")
    return grown
```

- [ ] **Step 2: Write the three failing tests**

Append at the end of `tests/modules/runs/application/services/test_replan_service.py`:

```python
def test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        with_a3(w)
        held_by_other(w, 12)
        with pytest.raises(ClaimedError) as young:
            resume_of(w, pre)
        held_by_other(w, 27)
        with pytest.raises(ClaimedError) as old:
            resume_of(w, pre)
        pauses = Pauses({number: partial(aged, w, number) for number in range(1, BOARD_WAIT_POLLS)})
        answer = replan_of(w, pre, pause=pauses)

    text = held_text(w)
    assert (str(young.value) != str(old.value), refusal_text(young.value), refusal_text(old.value)) == (
        True, text, text,
    )
    assert (answer, pauses.seconds) == (PlanRefused(text), [60.0] * 29)
    assert (refusal_notices(w), refused_comments(w)) == (
        [{"code": "board_change_refused", "text": text}], [refused_body(w, pre, text)],
    )


def test_a_held_card_never_freed_answers_refused_after_thirty_reads_naming_the_card_and_the_run():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_a3(w)
        held_by_other(w, 12)
        with pytest.raises(ClaimedError) as direct:
            resume_of(w, pre)
        answer = replan_of(w, pre, pause=pauses)

    text = refusal_text(direct.value)
    assert (answer, w.ids["a1"] in text, OTHER in text, pauses.seconds, replan_notices(w)) == (
        PlanRefused(text), True, True, [60.0] * 29, [],
    )


def test_a_story_blocked_from_outside_by_a_card_nobody_runs_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        grown = blocked_from_outside(w)
        with pytest.raises(StoryBlockedError) as direct:
            resume_of(grown, pre)
        answer = replan_of(grown, pre, pause=pauses)

    text = refusal_text(direct.value)
    assert (answer, pauses.seconds) == (PlanRefused(text), [60.0] * 29)
    assert (text.startswith("StoryBlockedError: "), grown.ids["B"] in text, grown.ids["X"] in text) == (
        True, True, True,
    )
    assert (told(w), refused_comments(w)) == ([text], [refused_body(w, pre, text)])
```

- [ ] **Step 3: Run the new tests to verify the first fails for the right reason**

Run: `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k "held_card or blocked_from_outside"`
Expected:
- `test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal` FAILS: the answer's detail still holds `(pid ... on this-host, heartbeat ...s ago)` (and with the old text the count restarts at every read, so the answer comes only at `BOARD_WAIT_LIMIT`, with many notices).
- `test_a_held_card_never_freed_..._naming_the_card_and_the_run` FAILS: the answer's text holds the pid/host/age, so it is not equal to `refusal_text(direct.value)`.
- `test_a_story_blocked_from_outside_...` may already PASS (its text is unchanged by this card); that is expected — it pins the stop condition for `StoryBlockedError`.

If any of these fails for another reason (no `ClaimedError` raised, `LeaseLostError`, a different refusal), stop and look at `held_by_other` before touching `replan_service.py`.

- [ ] **Step 4: Use `refusal_text` in `replan`**

In `unlit/modules/runs/application/services/replan_service.py`:

After the line
```python
from unlit.modules.runs.application.logic.pending_work import plan_changes
```
add
```python
from unlit.modules.runs.application.logic.refusal_text import refusal_text
```

Replace
```python
            except _REFUSED as error:
                text = f"{type(error).__name__}: {error}"
```
with
```python
            except _REFUSED as error:
                text = refusal_text(error)
```

In the `replan` docstring replace
```
        `RecordsRefusedError` (the store refused a read); its text is `<error type name>: <message>`. A refused
        preflight leaves `watch` asked. A refused pick leaves `watch` not asked, so the next read makes the pick again,
```
with
```
        `RecordsRefusedError` (the store refused a read); its text is `refusal_text(error)`, that is
        `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid, host and
        heartbeat age. A refused preflight leaves `watch` asked. A refused pick leaves `watch` not asked, so the next
        read makes the pick again,
```

No other line of `replan_service.py` changes.

- [ ] **Step 5: Run both test files**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py tests/modules/runs/application/services/test_replan_service.py`
Expected: all pass, the existing tests included (`test_each_refusal_of_the_board_is_waited_for` still raises a `ClaimedError` and is waited for; the other tests' texts are of non-`ClaimedError` errors and are unchanged).

If a non-`ClaimedError` refusal is seen to change between two reads of an unchanged board, stop (spec stop condition) and report it.

- [ ] **Step 6: Lint, architecture, size**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. If `no-duplicates` flags `blocked_from_outside` against `a_done_card_before_b1`, fold both into one local helper `with_blocker(w, seed: CardSeed, story: str) -> Wired` (adds `seed`, answers `w` with it among its ids, after `rechained(grown, story, seed.title)`) and call it from both; do not loosen the guard.

Run: `git diff -M --numstat main...HEAD -- unlit tests` plus the working tree (`git diff -M --numstat -- unlit tests`)
Expected: well under 400 changed lines (about 200).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a held card is one refusal however old its holder's heartbeat is"
```

---

## Self-review against the spec

- `refusal_text` contract (non-claimed text, claimed text from `key`/`run_id`, `:`/`/` in name, one text for two ages and for two holders, no pid/host/age, docstring): Task 1, rows `a_shape_error`, `a_held_card`, `a_held_branch`, `two_ages_of_one_holder_give_one_text`, `two_holders_of_one_run_give_one_text`, `never_the_pid_host_or_age`, `a_subclass_keeps_its_name`.
- `replan` uses `refusal_text` at the one place, feeding told set, count, notice, comment, `PlanRefused`; docstring sentence: Task 2 Step 4.
- Service tests 1-3 with their asserts (`PlanRefused`, `[60.0] * 29`, one notice, one comment equal to `refused_body`, direct preflights' `str` differing, `replan_notices(w) == []`, `StoryBlockedError` naming `B` and the outside card): Task 2 Step 2.
- Existing tests unchanged: Task 2 Step 5.
- Error paths unchanged (only `_REFUSED` calls `refusal_text`): Task 2 Step 4 changes only that branch.
- Out of scope respected: `errors.py`, `wired.py`, `tests/fakes/`, limits and comment wording untouched.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 0f246e77 -->
