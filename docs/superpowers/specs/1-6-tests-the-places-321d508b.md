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
