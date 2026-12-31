<!-- spec: docs/superpowers/specs/1-6-tests-the-places-321d508b.md (prepended below) -->

# 1.6 tests: the places when the line is broken (plan card 6)

Card `321d508b`, milestone "slot line" (`ca745332`), Plan-Key `slot-line/faults`.

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Parent plan:
`docs/superpowers/plans/2026-12-29-slot-line.md` on the same branch, "Card 6" and "Rules for every card". Citations
below are `design:<line>` in that file. Where this spec and the design or the plan differ, the card (and so this
spec) is right.

## 1. Goal

No error of the line, and no mistake in its code, leaves `LineService`; each one can be read as the class's fault.
This card adds **tests only**: one new file,
`tests/modules/resources/application/services/test_line_service_faults.py`. It changes no file of `unlit/`. The one
exception: a test of this card that fails over the code of card 1.5 is a defect of card 1.5. The fix goes into
`unlit/modules/resources/application/services/line_service.py` only, in this card, and the result note says what was
wrong.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| L3: no error of the line, and no mistake in its code, reaches the step. | design:29 |
| L14: a line that cannot be used is not silent; its error is readable. | design:40 |
| D12: per class, the text of the line's last failure: `str(error)` for `SlotLineUnavailable`, else `<type>: <text>`. | design:113-116 |
| 4.4: no method raises; every body is in one `try`; the answers on error (`standing` `(0, 0)` and the fault set, the place kept; `refused` with any error that is not `SlotLineUnavailable` gives up the place it worked on and answers `None`; `leave` `False`; `fault` `None`). | design:221-258 |
| Section 6: a full disk leaves a place without a ticket that stands behind every ticket; a file in the folder's place or a mistake in the line's code means "nobody ahead" and the fault shows. | design:406-427 |
| Rules: real code wired as `bootstrap/` wires it; the line is no edge, so no fake and no stand-in class for it, nothing added to `tests/fakes/`. `monkeypatch` replaces one method of the real port object for one test, as `tests/modules/workflow/application/services/test_slot_wait.py` does with `release`. | card, plan "Rules for every card" |
| No sleeps, no wall clock; temporary files only in the sandbox of `tests/fakes/edges.py`. | card, `CLAUDE.md` |
| No `#` comments in `tests/`; docstrings state the contract only. No existing test is edited. | card, `CLAUDE.md` |

## 3. What the code under test promises (card 1.5)

`LineService(line: SlotLine)` in `unlit/modules/resources/application/services/line_service.py`:

- `standing(kind, place) -> (ahead, passes)`. On any error `(0, 0)`, the fault of `kind` set, the place kept. A
  count that works clears the fault of `kind` (and only of `kind`).
- `refused(kind, place, reason) -> int | None`. A new place for `NEW_PLACE` or a number not held. A place without a
  ticket asks `take` once per call; a `SlotLineUnavailable` leaves it without one and sets the fault. Any other error
  gives up the place the call worked on (forgotten, its ticket dropped) and answers `None`, the fault set.
- `leave(place) -> bool`. `False` on any error.
- `fault(kind) -> str | None`. `str(error)` for `SlotLineUnavailable`, `"<type>: <text>"` for any other error.
- Places are numbered from 1 per service, one counter for both classes, never given twice.

The port is `FlockSlotLine` over `<data>/governor/line`. A **file** at `governor/line/gate` breaks the `gate` line
in a real way: `ahead` raises `SlotLineUnavailable` (its listing fails with "Not a directory") and `take` raises
`SlotLineUnavailable` (its `mkdir` fails). The `agent` line is not touched. Unlinking the file repairs it: a missing
class folder counts 0 and `take` creates it.

## 4. Test file and conventions

`tests/modules/resources/application/services/test_line_service_faults.py`. `uv run xarch where` puts it in the
integration tier, mirroring `application/services/` of module `resources`; it may import `tests/fakes/`,
`bootstrap/`, and the module's `application/services/`, `application/ports/`, `domain/` and `contract/`.

- Module docstring: the places of this process kept by `LineService` when the line `bootstrap/` wires is broken or
  its code makes a mistake.
- The same helpers as the sibling `test_line_service.py`, defined again in this file (a test file imports no test
  file): `GOVERNOR = DATA / "unlit" / "governor"`, `line()` = `wired_app(governed=True).ports.resources.line`,
  `service()` = `LineService(line())`. Each `line()` and `service()` is a process of its own in the line.
- A broken `gate` line: `(GOVERNOR / "line").mkdir(parents=True)` and `(GOVERNOR / "line" / "gate").write_text(...)`;
  repaired with `.unlink()`. The sandbox is fresh for each test.
- A mistake in the line's code: `wired = line()`, `places = LineService(wired)`, then
  `monkeypatch.setattr(wired, "<method>", raising)` where `raising` raises `RuntimeError("boom")`. "Working again"
  is `monkeypatch.undo()`.
- The tests are plain test functions, as in the sibling file: this is a service's test, not a use case driven
  through a controller, so the one Given / When / Then table rule for use cases does not apply.
- The two tests named by the card as a sign that card 1.5 was split,
  `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again` and
  `test_the_count_starts_again_when_the_number_ahead_falls`, are already in `test_line_service.py`. They are **not**
  written again here.

## 5. Tests (all integration tier)

Tier for every row: integration. Each test drives the real `LineService` over the real `FlockSlotLine`, wired as
`bootstrap/` wires it, in the sandbox; the only change is a real broken file, or one method of the real port object
replaced for one test. Asserted is what the service answers and what a second, real line reads back. No row needs a
fake of `unlit`'s own code.

1. `test_a_line_that_cannot_be_read_says_why_and_stops_saying_it_once_it_works`
   - Given a file at `governor/line/gate`.
   - `standing("gate", NEW_PLACE)` is `(0, 0)`; `fault("gate")` equals `str(e)` of the `SlotLineUnavailable` that
     `line().ahead("gate", None)` raises (caught with `pytest.raises`), so it is the error's own text, not a fixed
     string; `fault("agent")` is `None`.
   - The file unlinked: the next `standing("gate", NEW_PLACE)` is `(0, 0)` and `fault("gate")` is `None`.

2. `test_a_place_without_a_ticket_has_every_ticket_ahead_and_counts_its_refusals`
   - Given a file at `governor/line/gate`; `first = service()`.
   - `place = first.refused("gate", NEW_PLACE, "line")` is `1`; `first.fault("gate")` is truthy (the take failed).
   - `first.refused("gate", place, "line")` is `place`.
   - `first.standing("gate", place)` is `(0, 0)` while the file is there.
   - The file unlinked; `service().refused("gate", NEW_PLACE, "limit")` is `1` (that service's ticket is 1).
   - `first.standing("gate", place)` is `(1, 2)`: no ticket, so every live ticket is ahead; two `line` refusals in a
     row; `first.fault("gate")` is `None`.

3. `test_a_place_without_a_ticket_takes_one_once_it_can`
   - Given a file at `governor/line/gate`; `place = places.refused("gate", NEW_PLACE, "limit")`; `line().ahead`
     cannot be asked while the file is there, so nothing else is checked before the repair.
   - The file unlinked; `places.refused("gate", place, "limit")` is `place`.
   - `service().standing("gate", NEW_PLACE)` is `(1, 0)`: another process now sees the ticket.
   - `places.leave(place)` is `True`, and after it `line().ahead("gate", None)` is `0`.

4. `test_a_mistake_in_the_count_counts_nobody_and_is_named`
   - Given `place = places.refused("gate", NEW_PLACE, "line")` over `wired`, then `ahead` of `wired` raising
     `RuntimeError("boom")`.
   - `places.standing("gate", place)` is `(0, 0)`; `places.fault("gate")` is `"RuntimeError: boom"`;
     `places.fault("agent")` is `None`.
   - `monkeypatch.undo()`: `places.standing("gate", place)` is `(0, 1)` (the place was kept, its count too) and the
     fault is `None`.

5. `test_a_mistake_in_taking_a_ticket_answers_no_place_and_leaves_none_behind`
   - Given `take` of `wired` raising `RuntimeError("boom")`.
   - `places.refused("gate", NEW_PLACE, "limit")` is `None`; `places.fault("gate")` is `"RuntimeError: boom"`.
   - `service().standing("gate", NEW_PLACE)` is `(0, 0)` and `line().ahead("gate", None)` is `0`.
   - `places.leave(1)` is `False`: the place was forgotten.

6. `test_a_mistake_while_a_named_place_is_refused_gives_that_place_up`
   - Given a file at `governor/line/gate` and `place = places.refused("gate", NEW_PLACE, "limit")` (a place without a
     ticket); then `take` of `wired` raising `RuntimeError("boom")`.
   - `places.refused("gate", place, "limit")` is `None`; `places.fault("gate")` is `"RuntimeError: boom"`.
   - `monkeypatch.undo()` and the file unlinked: `places.refused("gate", place, "limit")` is a number other than
     `place`; `line().ahead("gate", None)` is `1` (the new place has a ticket); `places.leave(place)` is `False`.

7. `test_a_mistake_in_dropping_a_ticket_is_no_error_of_leave`
   - Given `place = places.refused("gate", NEW_PLACE, "limit")` over `wired` (it has a ticket); then `drop` of
     `wired` raising `RuntimeError("boom")`.
   - `places.leave(place)` is `False` and raises nothing; `places.leave(place)` once more is `False`.

8. `test_a_place_this_service_never_gave_is_a_new_one`
   - `places.refused("gate", 7, "limit")` is `1`, not `7`; `places.refused("gate", NEW_PLACE, "limit")` is `2`
     (naming 7 reserved nothing and did not move the counter).
   - `places.standing("gate", 7)` is `(2, 0)` (every live ticket, a count of 0) and `places.leave(7)` is `False`.
   - `line().ahead("gate", None)` is `2`: the numbers 1 and 2 each hold one ticket.

9. `test_the_two_classes_keep_their_lines_apart`
   - `g = s.refused("gate", NEW_PLACE, "line")` and `a = s.refused("agent", NEW_PLACE, "limit")` on one service `s`:
     `g == 1`, `a == 2` (one counter for both classes).
   - `t = service()`; `tg = t.refused("gate", NEW_PLACE, "limit")`.
   - `t.standing("gate", tg)` is `(1, 0)`; `t.standing("agent", NEW_PLACE)` is `(1, 0)`; `s.standing("gate", g)` is
     `(0, 1)`; `s.standing("agent", a)` is `(0, 0)`.
   - `s.leave(g)` is `True`: `t.standing("gate", tg)` is `(0, 0)` and `t.standing("agent", NEW_PLACE)` is still
     `(1, 0)`.
   - The faults of the two classes apart are already shown by test 1 here and by
     `test_a_count_that_works_clears_only_its_own_class_s_fault` in the sibling file; this test does not break a
     folder (both class folders exist by now, so a file cannot take their place).

Every exact number above follows from the docstrings of `line_service.py` and `flock_slot_line.py`. If one is wrong
because the code is wrong, fix `line_service.py` (section 1). If it is wrong because this spec misread the code, fix
the test and say so in the note. The test still shows the behavior the card names.

## 6. Error paths covered

| Failure | Where it comes from | Test |
|---|---|---|
| `ahead` raises `SlotLineUnavailable` | a file where the class folder should be | 1, 2, 9 |
| `take` raises `SlotLineUnavailable` | the same file | 2, 3, 6 |
| `ahead` raises some other error | `monkeypatch` | 4 |
| `take` raises some other error, new place | `monkeypatch` | 5 |
| `take` raises some other error, named place | `monkeypatch` | 6 |
| `drop` raises | `monkeypatch` | 7 |

## 7. Out of scope

- The claim, `ClaimSlot.place`, the governor, the waiting text with its `line fault:` suffix and the controller: card
  1.7 (design:113-116 shows the text; this card only shows that `fault` can be read).
- A place named with another class than the one it was given for (for example `standing("agent", g)` for a `gate`
  place). The service does not check it, and the design gives callers one class per wait. Pinning it would change
  the contract of `line_service.py`, which this card may do only to fix a defect a listed test shows. Left to the
  governor card (1.7), whose callers pass the claim's class.
- A port method that hangs instead of raising (design:256-258): not testable without a clock or a thread left
  running, and not an error.
- Every change to the adapter `flock_slot_line.py`, to `tests/fakes/`, to `architecture/` and to existing tests.

## 8. Stop conditions

- A fault that can only be produced by replacing `unlit`'s own code wholesale (a stand-in class): stop and report.
  None is needed: every row above uses a real file or one replaced method of the real port object.
- More than about 350 changed lines by `git diff -M --numstat` (specs and plans not counted): stop and say where to
  split (tests 1-3 apart from tests 4-9). The estimate is about 110-150.
- An existing test fails: stop and report; do not adapt it.

## 9. Verification in a step

Only these commands, per the card's step rule:

- `uv run pytest -q tests/modules/resources/application/services/test_line_service_faults.py tests/modules/resources/application/services/test_line_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the full gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).

---

# 1.6 tests: the places when the line is broken — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pin with integration tests that no error of the slot line, and no mistake in its code, leaves `LineService`, and that each one can be read through `fault(kind)`.

**Architecture:** One new test file, `tests/modules/resources/application/services/test_line_service_faults.py`, drives the real `LineService` over the real `FlockSlotLine` that `bootstrap/` wires (`wired_app(governed=True).ports.resources.line`) in the sandbox of `tests/fakes/edges.py`. A line is broken by a real file at `governor/line/gate`; a mistake in the line's code is one method of the real port object replaced with `monkeypatch.setattr` for one test. No file of `unlit/` changes unless a test shows a defect of `line_service.py` (spec section 1).

**Tech Stack:** Python, pytest (`monkeypatch`, `pytest.raises`), uv, ruff, xarch.

**Spec:** `docs/superpowers/specs/1-6-tests-the-places-321d508b.md` (prepended above).

## Global Constraints

- Tests only: one new file `tests/modules/resources/application/services/test_line_service_faults.py`. No other file changes, except `unlit/modules/resources/application/services/line_service.py` if a listed test fails over the card 1.5 code (then the result note says what was wrong).
- Real code wired as `bootstrap/` wires it; no fake and no stand-in class for the line; nothing added to `tests/fakes/`. `monkeypatch` replaces one method of the real port object for one test.
- No sleeps, no wall clock; temporary files only in the sandbox of `tests/fakes/edges.py` (`DATA`).
- No `#` comments in `tests/`; docstrings state the contract only. No existing test is edited.
- The file defines its own helpers `GOVERNOR`, `line()`, `service()` (a test file imports no test file).
- Do not write again `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again` or `test_the_count_starts_again_when_the_number_ahead_falls`; they are in `test_line_service.py`.
- At most about 350 changed lines (`git diff -M --numstat`, specs and plans not counted); estimate ~150.
- Step verification is only: `uv run pytest -q tests/modules/resources/application/services/test_line_service_faults.py tests/modules/resources/application/services/test_line_service.py`, `uv run ruff check`, `uv run xarch check --strict`. Never run the whole suite or whole folders in a step.

## Review Focus

1. A broken line's fault text is the error's own text, not a fixed string — test 1 compares `fault("gate")` with `str(e)` of the error a second real line raises.
2. A fault of one class does not leak into the other class — tests 1 and 4 assert `fault("agent") is None`.
3. A place without a ticket (taken while the line was broken) must not stand ahead of tickets taken later — test 2 asserts `(1, 2)`: every live ticket is ahead of it.
4. A mistake in `take` for a named place must give that place up so the next ask gets a fresh number and leaves exactly one ticket — test 6.
5. A mistake in `drop` must neither raise from `leave` nor leave the place held so a second `leave` succeeds — test 7.

All five are pinned by tests in Task 1.

## File Structure

- Create: `tests/modules/resources/application/services/test_line_service_faults.py` — integration tests of `LineService` when the wired line is broken or its code raises. `uv run xarch where` places it in the integration tier mirroring `unlit/modules/resources/application/services/`; it may import `tests/fakes/`, `bootstrap/`, and the module's `application/services/`, `application/ports/`, `domain/`, `contract/`.

The code under test (read it before Step 1):
- `unlit/modules/resources/application/services/line_service.py` (`LineService.standing`, `refused`, `leave`, `fault`).
- `unlit/modules/resources/adapters/.../flock_slot_line.py` (`find unlit -name flock_slot_line.py`): `take` raises `SlotLineUnavailable` for any `OSError` of `mkdir` (a file at `line/gate` gives `FileExistsError`); `ahead` raises `SlotLineUnavailable` for an `OSError` of the listing (a file gives `NotADirectoryError`) and answers 0 for a missing folder.
- `unlit/modules/resources/contract/commands.py`: `NEW_PLACE = 0`.
- Sibling `tests/modules/resources/application/services/test_line_service.py` for the helpers' shape.

---

### Task 1: The places when the line is broken

**Files:**
- Create: `tests/modules/resources/application/services/test_line_service_faults.py`
- Fix only if a test shows a defect: `unlit/modules/resources/application/services/line_service.py`

**Interfaces:**
- Consumes (all existing, card 1.5):
  - `LineService(line: SlotLine)`; `standing(kind: SlotKind, place: int | None) -> tuple[int, int]`; `refused(kind: SlotKind, place: int | None, reason: str) -> int | None`; `leave(place: int | None) -> bool`; `fault(kind: SlotKind) -> str | None`.
  - `SlotLine.ahead(kind, ticket: int | None) -> int`, `SlotLine.take(kind) -> int`, `SlotLine.drop(kind, ticket: int) -> bool`.
  - `SlotLineUnavailable` from `unlit.modules.resources.domain.errors`.
  - `NEW_PLACE` from `unlit.modules.resources.contract`.
  - `DATA`, `wired_app` from `tests.fakes.edges`.
- Produces: nothing other tasks use.

Expected values were traced through the code before writing; with the card 1.5 code every test is expected to pass at once. The cycle is still RED-first: Step 2 runs the file with the tests' assertions in place and must show them collected and run; if any fails, Step 3 decides whether the code or the test is wrong.

- [ ] **Step 1: Write the test file**

Create `tests/modules/resources/application/services/test_line_service_faults.py` with exactly this content:

```python
"""The places of this process kept by `LineService` when the line `bootstrap/` wires is broken or its code makes a
mistake."""
import pytest

from tests.fakes.edges import DATA, wired_app
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.contract import NEW_PLACE
from unlit.modules.resources.domain.errors import SlotLineUnavailable

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def line() -> SlotLine:
    """The line of a new program as `bootstrap/` wires it, the governor on: a process of its own."""
    return wired_app(governed=True).ports.resources.line


def service() -> LineService:
    """A `LineService` over the line of a new program: a process of its own."""
    return LineService(line())


def break_the_gate_line() -> None:
    """Put a file where the folder of the `gate` line belongs."""
    (GOVERNOR / "line").mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line" / "gate").write_text("not a folder")


def repair_the_gate_line() -> None:
    """Remove the file put by `break_the_gate_line`."""
    (GOVERNOR / "line" / "gate").unlink()


def raising(*args, **kwargs):
    """Stands for a mistake in the line's code."""
    raise RuntimeError("boom")


def test_a_line_that_cannot_be_read_says_why_and_stops_saying_it_once_it_works():
    break_the_gate_line()
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    with pytest.raises(SlotLineUnavailable) as raised:
        line().ahead("gate", None)
    assert places.fault("gate") == str(raised.value)
    assert places.fault("agent") is None

    repair_the_gate_line()
    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate") is None


def test_a_place_without_a_ticket_has_every_ticket_ahead_and_counts_its_refusals():
    break_the_gate_line()
    first = service()
    place = first.refused("gate", NEW_PLACE, "line")

    assert place == 1
    assert first.fault("gate")
    assert first.refused("gate", place, "line") == place
    assert first.standing("gate", place) == (0, 0)

    repair_the_gate_line()
    second = service()
    assert second.refused("gate", NEW_PLACE, "limit") == 1
    assert first.standing("gate", place) == (1, 2)
    assert first.fault("gate") is None


def test_a_place_without_a_ticket_takes_one_once_it_can():
    break_the_gate_line()
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    repair_the_gate_line()
    assert places.refused("gate", place, "limit") == place
    assert service().standing("gate", NEW_PLACE) == (1, 0)
    assert places.leave(place) is True
    assert line().ahead("gate", None) == 0


def test_a_mistake_in_the_count_counts_nobody_and_is_named(monkeypatch):
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "line")
    monkeypatch.setattr(wired, "ahead", raising)

    assert places.standing("gate", place) == (0, 0)
    assert places.fault("gate") == "RuntimeError: boom"
    assert places.fault("agent") is None

    monkeypatch.undo()
    assert places.standing("gate", place) == (0, 1)
    assert places.fault("gate") is None


def test_a_mistake_in_taking_a_ticket_answers_no_place_and_leaves_none_behind(monkeypatch):
    wired = line()
    places = LineService(wired)
    monkeypatch.setattr(wired, "take", raising)

    assert places.refused("gate", NEW_PLACE, "limit") is None
    assert places.fault("gate") == "RuntimeError: boom"
    assert service().standing("gate", NEW_PLACE) == (0, 0)
    assert line().ahead("gate", None) == 0
    assert places.leave(1) is False


def test_a_mistake_while_a_named_place_is_refused_gives_that_place_up(monkeypatch):
    break_the_gate_line()
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "limit")
    monkeypatch.setattr(wired, "take", raising)

    assert places.refused("gate", place, "limit") is None
    assert places.fault("gate") == "RuntimeError: boom"

    monkeypatch.undo()
    repair_the_gate_line()
    again = places.refused("gate", place, "limit")
    assert isinstance(again, int) and again != place
    assert line().ahead("gate", None) == 1
    assert places.leave(place) is False


def test_a_mistake_in_dropping_a_ticket_is_no_error_of_leave(monkeypatch):
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "limit")
    monkeypatch.setattr(wired, "drop", raising)

    assert places.leave(place) is False
    assert places.leave(place) is False


def test_a_place_this_service_never_gave_is_a_new_one():
    places = service()

    assert places.refused("gate", 7, "limit") == 1
    assert places.refused("gate", NEW_PLACE, "limit") == 2
    assert places.standing("gate", 7) == (2, 0)
    assert places.leave(7) is False
    assert line().ahead("gate", None) == 2


def test_the_two_classes_keep_their_lines_apart():
    s = service()
    g = s.refused("gate", NEW_PLACE, "line")
    a = s.refused("agent", NEW_PLACE, "limit")

    assert g == 1
    assert a == 2

    t = service()
    tg = t.refused("gate", NEW_PLACE, "limit")
    assert t.standing("gate", tg) == (1, 0)
    assert t.standing("agent", NEW_PLACE) == (1, 0)
    assert s.standing("gate", g) == (0, 1)
    assert s.standing("agent", a) == (0, 0)

    assert s.leave(g) is True
    assert t.standing("gate", tg) == (0, 0)
    assert t.standing("agent", NEW_PLACE) == (1, 0)
```

Notes for the engineer:
- `second = service()` in test 2 (instead of the spec's bare `service().refused(...)`) keeps that program's ticket in a live object for the rest of the test; the behavior pinned is the same.
- `break_the_gate_line` uses `exist_ok=True` on `GOVERNOR / "line"` only so it is safe to call once per test; the sandbox is fresh for each test.
- `raising` takes `*args, **kwargs` so the same function replaces `ahead(kind, ticket)`, `take(kind)` and `drop(kind, ticket)`.
- Why the numbers hold (from the docstrings of `line_service.py` and `flock_slot_line.py`):
  - Test 2 `(1, 2)`: the place has no ticket, so `ahead("gate", None)` counts the other program's live ticket 1; its two `"line"` refusals made `passes` 2, and no count worked before, so nothing reset it.
  - Test 4 `(0, 1)`: ticket 1 has nobody below it; the one `"line"` refusal is kept because the failed count changed nothing.
  - Test 6: the give-up forgets place 1, so naming it again is a number not held and gives the new place 2 with ticket 1.
  - Test 8: `standing("gate", 7)` asks `ahead("gate", None)`, which counts the two tickets this instance holds.
  - Test 9: after `s.leave(g)` the probe of `gate/1.lock` obtains its lock, so it is dead and not counted.

- [ ] **Step 2: Run the new file and the sibling file**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/services/test_line_service_faults.py tests/modules/resources/application/services/test_line_service.py`
Expected: 9 new tests collected and run, all PASS, and every test of `test_line_service.py` still PASS.

If a new test fails, go to Step 3. If an existing test fails, stop and report (spec section 8); do not adapt it.

- [ ] **Step 3: Only if a new test failed — decide code or test**

Read the failing assertion against the docstrings of `line_service.py` and `flock_slot_line.py`.
- If the code breaks its own docstring (a defect of card 1.5): fix it in `unlit/modules/resources/application/services/line_service.py` only, smallest change, keeping every method inside its one `try` so no method raises. Re-run Step 2. Write in the card's result note what was wrong.
- If the spec misread the code: change only the expected value in the test, keeping the behavior the test's name states, and say so in the note.
- If the fault can only be made by replacing `unlit`'s code wholesale with a stand-in class: stop and report (spec section 8).

- [ ] **Step 4: Lint and architecture gates**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations (the file sits in the integration tier; it imports only `tests.fakes.edges`, `pytest` and `unlit.modules.resources.{application.ports, application.services, contract, domain}`; it has no `#` comments).

If ruff reports the unused-argument or import-order rules, fix the file (e.g. reorder imports as ruff asks); do not add `# noqa`.

- [ ] **Step 5: Check the size**

Run: `git add -N tests/modules/resources/application/services/test_line_service_faults.py && git diff -M --numstat`
Expected: about 150 lines added, well under 350. If over 350, stop and report: split tests 1-3 apart from tests 4-9.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/resources/application/services/test_line_service_faults.py
git commit -m "test(resources): LineService answers and names every fault of a broken line"
```

(If Step 3 changed `line_service.py`, add it to the same commit and use `fix(resources): ...` naming the defect.)

---

## Self-review

- Spec coverage: section 5 rows 1-9 → the nine tests of Task 1, same names, same assertions; section 6 error paths: `ahead`/`take` `SlotLineUnavailable` (tests 1, 2, 3, 6), `ahead` other error (4), `take` other error new place (5) and named place (6), `drop` (7). Section 4 helpers and docstring → Step 1. Section 8 stop conditions → Steps 2, 3, 5. Section 9 verification → Steps 2 and 4.
- Placeholders: none; the whole file is given.
- Types: `SlotLineUnavailable`, `NEW_PLACE`, `LineService` methods and `SlotLine` methods match the code read on 2026-12-30.
- Review Focus: each line is pinned by a named test in Task 1.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 903e4f43 -->
