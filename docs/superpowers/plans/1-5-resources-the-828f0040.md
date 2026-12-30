# 1.5 resources: the places of this process — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `LineService` keeps the places of this process in the slot line (number, ticket, count of `line` refusals,
number ahead at its last count, fault text per class), built over the real `FlockSlotLine` that `bootstrap/` wires
into `ResourcesPorts.line`; no use case calls it yet.

**Architecture:** A new service `unlit/modules/resources/application/services/line_service.py` over the port
`SlotLine`, with one private mutable record `_Place` per held place and a `threading.Lock` that guards only its own
dictionaries and counter; every port call and every clean-up runs outside the lock; no method raises. The contract
gains the constant `NEW_PLACE = 0`. `bootstrap/` gains `ResourcesPorts.line` filled with
`FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())`. One integration test file drives the service
over the line of `wired_app(governed=True)`, two apps on one sandbox standing for two processes.

**Tech Stack:** Python 3.13, `threading.Lock`, `fcntl.flock` (inside the existing adapter), pytest.

**Spec:** `docs/superpowers/specs/1-5-resources-the-828f0040.md` (copied in full at the end of this plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. Docstrings state the contract only.
- No fake, mock or stand-in class for `SlotLine`; nothing added to `tests/fakes/`.
- No test sleeps, reads the wall clock, or writes outside the sandbox / `tmp_path`; never set `TMPDIR`.
- No existing test edited; `GovernorService` and `ResourcesController` unchanged.
- No new event kind, command, option, exit code, or `runs.db` shape; no version bump.
- Run `uv run xarch where <path>` before creating each file.
- Write no at sign before a name in a comment, a commit message or a test text.
- Not changed: `flock_slot_line.py`, `pyproject.toml`, `uv.lock`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/fakes/`, every existing test.
- `ClaimSlot` gains no `place` field in this card.
- STEP LIMIT: never run the whole suite or whole folders; run only the commands named in the steps. The verify step runs the gates.
- Line length 140 (`ruff.toml`); imports sorted (`ruff` rule `I`): stdlib, then `pytest`, then `tests.*`, then `unlit.*`; within a `from` import, UPPER_CASE names first, then CamelCase.
- Size: about 250 changed lines by `git diff -M --numstat` (plans and specs not counted). Past 350: stop; move `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again` and `test_the_count_starts_again_when_the_number_ahead_falls` to card 1.6 and say so in the result note.

## Review Focus

1. A held place whose first `standing` comes after several `refused(..., "line")`: nothing is remembered yet, so the
   count is kept, not reset. Pinned by `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again`
   (three `refused` before the first `standing`, which must answer `(0, 3)`).
2. `leave` of a place without a ticket (taken while the line was broken): `True`, no `drop`, no error, and the place is
   gone. Pinned by the added test `test_a_place_taken_while_the_line_was_broken_is_left_without_a_ticket`.
3. The give-up `drop` in `refused` runs after the lock is released. No test in this card can reach the give-up path
   without `monkeypatch` (card 1.6 owns those tests); the reviewer checks that `_give_up` is called in the `except`
   arm, after every `with self._lock:` block has exited, and that `_give_up` calls `drop` outside its own `with`.
4. Faults per class: a broken `gate` line neither sets nor clears the `agent` fault, and a working `gate` count clears
   only `gate`. Pinned by `test_a_line_that_cannot_be_read_counts_nobody` (agent stays `None`) and the added
   `test_a_count_that_works_clears_only_its_own_class_s_fault` (agent's fault survives a good `gate` count).
5. `standing(kind, NEW_PLACE)` and `standing` of an unknown number record nothing: a later `refused` naming that number
   still gets a fresh place from the counter (1, then 2). Pinned by the added
   `test_counting_a_number_not_held_records_no_place`.

---

## The spec

(Copied verbatim from `docs/superpowers/specs/1-5-resources-the-828f0040.md`.)

> # 1.5 resources: the places of this process (plan card 5)
>
> Card `828f0040`, milestone "slot line" (`ca745332`), Plan-Key `slot-line/places`.
>
> Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
> (read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Parent plan:
> `docs/superpowers/plans/2026-12-29-slot-line.md` on the same branch, "Card 5" (line 226) and "Rules for every card"
> (lines 17-39). Citations below are `design:<line>` and `plan:<line>` in those files. Where this spec and the design
> differ, the card (and so this spec) is right.
>
> ## 1. Goal
>
> `LineService` keeps the places of this process: per waiting step a number this process gave it, the step's ticket in
> the class's line, how many `line` refusals it took in a row and how many stood ahead of it at its last count. It is
> built over the real `FlockSlotLine` as `bootstrap/` wires it. **No use case calls it yet**: `GovernorService` and
> `ResourcesController` do not change, and no claim, command or result names a place in this card (design:363-370,
> L8 at design:34).
>
> ## 2. Inherited constraints
>
> | Constraint | Source |
> |---|---|
> | L3: no error of the line, and no mistake in its code, reaches the step. | design:29, design:227-229 |
> | L6: no clock. Order from a counter, the bound from a count of asks. Nothing in the service reads a time. | design:33 |
> | L7: one place per wait, given up on every way the wait ends (this card: `leave` and the give-up in `refused`). | design:34, D6 design:84-89 |
> | L8: a claim that names no place touches no file of the line (`place=None` here). | design:34 |
> | L9: both classes, `agent` and `gate`, each with its own line and its own fault. | design:36 |
> | D4: the count of a place becomes 0 when the number ahead of it falls. | design:67-71 |
> | D7: a place is a counter of the process, from 1, never used twice; `NEW_PLACE = 0` asks for one; a place may exist without a ticket and is still counted. | design:90-97 |
> | D12: per class, the text of the line's last failure; `str(SlotLineUnavailable)` or `<type>: <text>`. | design:113-117 |
> | 4.3: `take`/`ahead` only under the class's gate lock, `drop` at any time; `drop` never raises. | design:189-219 |
> | 4.4: the four methods, their answers and the lock rule. | design:221-258 |
> | 4.8: `ResourcesPorts.line`, `FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())`. | design:363-370 |
> | Plan rules: real code, no fake or stand-in for `SlotLine`; no existing test edited; listed files never changed. | plan:17-39 |
>
> ## 3. Observable behavior
>
> ### 3.1 `NEW_PLACE`
>
> `unlit/modules/resources/contract/commands.py` defines `NEW_PLACE = 0` with a docstring: the place an ask names
> when it has none yet and wants one when it is refused. `unlit/modules/resources/contract/__init__.py` imports it
> and lists it in `__all__`. `ClaimSlot` does **not** gain a `place` field in this card.
>
> ### 3.2 Wiring
>
> - `unlit/bootstrap/ports.py`: `ResourcesPorts` gains `line: SlotLine` as its last field (after `slots`); `SlotLine`
>   is imported from `unlit.modules.resources.application.ports.slot_line`.
> - `unlit/bootstrap/app.py`, function `_resources` (find it and the imports by name; the file changed after the
>   design was written): `ResourcesPorts(..., line=FlockSlotLine(settings.data_dir / "governor" / "line",
>   FlockFiles()))`; `FlockSlotLine` is imported from `unlit.modules.resources.adapters.flock_slot_line`.
> - Building the app opens nothing and creates no folder (the adapter's contract, design:209-211). The
>   `GovernorService(...)` and `ResourcesController(...)` calls are unchanged.
> - **The one way out:** if `uv run xarch check --strict` refuses `LineService` because `bootstrap/` does not build it,
>   `_resources` builds `LineService(ports.line)` (the object unused) and the result note says so; card 1.7 hands it
>   to the governor. No other change to `bootstrap/` is allowed for it.
>
> ### 3.3 `LineService`
>
> `unlit/modules/resources/application/services/line_service.py`, signatures exactly:
>
> ```python
> class LineService:
>     def __init__(self, line: SlotLine) -> None: ...
>     def standing(self, kind: SlotKind, place: int | None) -> tuple[int, int]: ...
>     def refused(self, kind: SlotKind, place: int | None, reason: str) -> int | None: ...
>     def leave(self, place: int | None) -> bool: ...
>     def fault(self, kind: SlotKind) -> str | None: ...
> ```
>
> Building it calls no method of `line`. State: a `threading.Lock`; a place counter starting at 1, never reused; per
> place its class, its ticket (`int | None`), its count, and the number ahead at its last count (none until `standing`
> counted it once); per class the fault text (`None` at start).
>
> A place is "held" from the `refused` that gave it until `leave` or a give-up forgets it.
>
> **`standing(kind, place) -> (ahead, passes)`**
>
> | Input | Port call | Answer |
> |---|---|---|
> | `place=None` | none; no file or folder is touched | `(0, 0)` |
> | a held place with a ticket | `line.ahead(kind, ticket)` | `(n, count)` |
> | a held place without a ticket | `line.ahead(kind, None)` | `(n, count)` |
> | `NEW_PLACE`, or a number not held | `line.ahead(kind, None)` | `(n, 0)`; nothing is recorded |
>
> For a held place: when `n` is lower than the number remembered at its last count, its count becomes 0 first; then
> `n` is remembered. A first count (nothing remembered) keeps the count. A count that works sets the class's fault to
> `None`. Any error: `(0, 0)`; the class's fault becomes `str(error)` for `SlotLineUnavailable`, else
> `f"{type(error).__name__}: {error}"` (e.g. `RuntimeError: boom`); the place is kept.
>
> **`refused(kind, place, reason) -> int | None`**
>
> - `place=None`: `None`, no port call, nothing recorded.
> - `NEW_PLACE` or a number not held: a new place (the next counter value) of class `kind`, no ticket, count 0.
> - A held place: that same number.
> - Then, if the place has no ticket, `line.take(kind)` is called **once** in this call. A `SlotLineUnavailable` from it
>   is no defect: the place stays without a ticket, the class's fault becomes the error's text, and the call goes on.
> - Then the count becomes `count + 1` for `reason == "line"`, 0 for any other reason.
> - Answer: the place's number.
> - Any other error: the place this call worked on (new or named) is given up: forgotten, and its ticket dropped through
>   `line.drop`, each step ignoring a further error; the class's fault becomes `<type>: <text>`; answer `None`.
>
> **`leave(place) -> bool`**: a held place is forgotten and, when it has a ticket, `line.drop(its class, ticket)` is
> called: `True`. `False`, changing nothing and calling no port, for `None`, `NEW_PLACE` or a number not held (so a
> place left twice, or a number named after it was left, never touches another place). `False` on any error.
>
> **`fault(kind) -> str | None`**: the class's last failure text; `None` when its last count worked and no `take`
> failed since. A successful `take` does not clear it; only a count that works does. `None` on any error.
>
> **No method raises.** The whole body of each method is in one `try`; `except Exception` answers `(0, 0)`, `None`,
> `False`, `None` respectively.
>
> **The lock.** The `threading.Lock` guards the service's own dictionaries and counter only. No call of the port and
> no call of another method of the class is made while it is held; the clean-up of an `except` (the give-up's `drop`)
> runs after it was released. The class docstring says: `standing` and `refused` are called under the class's gate
> lock, `leave` and `fault` at any time; and that no method raises.
>
> Docstrings state the contract only (CLAUDE.md, "Rules for every card"). No `#` comments.
>
> ## 4. Tests
>
> One new file, `tests/modules/resources/application/services/test_line_service.py`, plus an empty
> `tests/modules/resources/application/services/__init__.py`. Tier: **integration** (`uv run xarch where` names this
> path "integration tier", mirroring `application/services/`), because the service runs over the real `FlockSlotLine`
> wired by `bootstrap/` with real `flock` files in the sandbox; the line is no edge, so a unit test with a fake would
> prove the fake (plan:27-29). The service is built in each test as
> `LineService(wired_app(governed=True).ports.resources.line)` (`tests/fakes/edges.py`); two `wired_app` objects on the
> one sandbox stand for two processes (an `flock` through another open file description is held against this one).
> The autouse fixture of `tests/modules/resources/application/conftest.py` empties the sandbox. `GOVERNOR = DATA /
> "unlit" / "governor"` as in `test_claim_slot.py`. These are tests of one service, not of a use case: each is a plain
> function; no `monkeypatch` is needed in this card. Class `gate` unless noted.
>
> | Test | Given / when / then |
> |---|---|
> | `test_a_step_that_names_no_place_stands_nowhere_and_touches_no_file` | `standing(gate, None) == (0, 0)`, `refused(gate, None, "limit") is None`, `leave(None) is False`; `GOVERNOR / "line"` does not exist; `fault("gate") is None`. |
> | `test_a_first_refusal_gives_a_place_and_a_ticket_others_see` | `refused(gate, NEW_PLACE, "limit")` answers a number `>= 1`; a second app's `ports.resources.line.ahead("gate", None) == 1`; its `ahead("agent", None) == 0` (L9). |
> | `test_a_place_sees_only_those_refused_before_it` | app A, then app B, each `refused(gate, NEW_PLACE, "limit")`; A's `standing(gate, a) == (0, 0)`, B's `standing(gate, b) == (1, 0)`; `standing(gate, NEW_PLACE)` on a third service `== (2, 0)`. |
> | `test_a_place_is_kept_from_ask_to_ask` | `p = refused(gate, NEW_PLACE, "limit")`; `refused(gate, p, "memory") == p` twice; another app still sees exactly 1 ahead (no second ticket). |
> | `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again` | `refused(..., "line")` three times on one place: `standing` answers `(0, 3)`; then `refused(..., "limit")`: `(0, 0)`. |
> | `test_the_count_starts_again_when_the_number_ahead_falls` | apps X and Y take places; Z: `p = refused(gate, NEW_PLACE, "limit")`; twice `standing(gate, p)` then `refused(gate, p, "line")` (answers `(2, 0)`, then `(2, 1)`); X `leave`s; `standing(gate, p) == (1, 0)`. |
> | `test_a_place_left_holds_nobody_back_and_leaving_twice_changes_nothing` | A and B take places; `A.leave(a) is True`; `B.standing(gate, b) == (0, 0)`; `A.leave(a) is False`; `A.leave(NEW_PLACE) is False`; `A.leave(999) is False`; B still `(0, 0)`. |
> | `test_leaving_a_place_twice_never_drops_a_later_place` | `p1 = refused(gate, NEW_PLACE, ...)`; `leave(p1)`; `p2 = refused(gate, NEW_PLACE, ...)`; `p2 != p1`; `leave(p1) is False`; another app sees 1 ahead. |
> | `test_a_line_that_cannot_be_read_counts_nobody` | a file written at `GOVERNOR / "line"`; `standing(gate, NEW_PLACE) == (0, 0)` and `fault("gate")` is a non-empty text, `fault("agent") is None`; `p = refused(gate, NEW_PLACE, "limit")` is an int (place kept without a ticket); `standing(gate, p) == (0, 0)`; nothing raised. Then the file removed: `standing(gate, p) == (0, 0)` and `fault("gate") is None` (a count that works clears it). |
>
> Run inside a step only:
> `uv run pytest -q tests/modules/resources/application/services/test_line_service.py tests/modules/resources/application/test_claim_slot.py`,
> `uv run ruff check`, `uv run xarch check --strict`. The verify step runs the gates.
>
> ## 5. Out of scope
>
> - The claim and the governor: `ClaimSlot.place`, `SlotWithheld.place`, the reason `line`, the fault suffix (card 1.7).
> - `LeaveLine` and leaving through the controller (card 1.8).
> - Every other fault test: `monkeypatch`ed `take`/`ahead`/`drop` raising other errors, the give-up path of `refused`,
>   `leave` and `fault` on error (card 1.6). The code for them is in this card; their tests are not.
> - The grant formula, `LINE_PATIENCE`, the step's wait (`SlotWaitService`), `unlit status` (other cards).
> - A place named with a class other than the one it was given for: callers never do it; this card fixes no behavior
>   for it.
> - Not changed: `GovernorService`, `ResourcesController`, `flock_slot_line.py`, every file listed at plan:33-37, every
>   existing test, `pyproject.toml`, `uv.lock`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/fakes/`.
>
> ## 6. Stops and size
>
> - Stop and say so if an existing test fails, or if a fix of `xarch check` asks for a change outside the card's files
>   (the one allowed way out is 3.2's).
> - About 195 changed lines by `git diff -M --numstat`, specs and plans not counted. Past 350: stop; the split moves
>   `test_each_line_refusal_in_a_row_...` and `test_the_count_starts_again_...` to card 1.6, and the note says so.
>
> ## 7. For the planner
>
> ### Global Constraints
>
> - No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
> - No fake, mock or stand-in class for `SlotLine`; nothing added to `tests/fakes/`.
> - No test sleeps, reads the wall clock, or writes outside the sandbox / `tmp_path`; never set `TMPDIR`.
> - No existing test edited; `GovernorService` and `ResourcesController` unchanged.
> - No new event kind, command, option, exit code, or `runs.db` shape; no version bump.
> - Run `uv run xarch where <path>` before creating each file.
> - Write no at sign before a name in a comment, a commit message or a test text.
>
> ### Review Focus
>
> - A held place whose first `standing` comes after several `refused("line")`: no number remembered yet, so the count
>   must be kept, not reset (the "none until counted once" rule).
> - `leave` of a place without a ticket (taken while the line was broken): `True`, no `drop` call, no error.
> - The give-up `drop` in `refused` must run after the lock is released; a `drop` inside the lock is a review reject.
> - Faults per class: a broken `gate` line must not set or clear the `agent` fault.
> - `standing(kind, NEW_PLACE)` and `standing` of an unknown number must record nothing (a later `refused` with that
>   number still gives a fresh place from the counter).

---

### Task 1: `NEW_PLACE`, `ResourcesPorts.line` and `LineService`

**Files:**
- Modify: `unlit/modules/resources/contract/commands.py` (add `NEW_PLACE` after `SlotKind`)
- Modify: `unlit/modules/resources/contract/__init__.py:1` and its `__all__`
- Modify: `unlit/bootstrap/ports.py:27-28` (import) and `:95-101` (`ResourcesPorts`)
- Modify: `unlit/bootstrap/app.py:102` (import) and `:358-363` (`_resources`)
- Create: `unlit/modules/resources/application/services/line_service.py`
- Create: `tests/modules/resources/application/services/__init__.py` (empty)
- Test: `tests/modules/resources/application/services/test_line_service.py`

**Interfaces:**
- Consumes (exists, do not change): `SlotLine` in `unlit/modules/resources/application/ports/slot_line.py` with
  `take(kind: SlotKind) -> int` (raises `SlotLineUnavailable`), `ahead(kind: SlotKind, ticket: int | None) -> int`
  (raises `SlotLineUnavailable`), `drop(kind: SlotKind, ticket: int) -> bool` (never raises);
  `FlockSlotLine(folder: Path, flocks: FlockFiles)` in `unlit/modules/resources/adapters/flock_slot_line.py`;
  `SlotLineUnavailable(text)` in `unlit/modules/resources/domain/errors.py` (`str(error) == text`);
  `SlotKind` in `unlit/modules/resources/domain/limits.py`; `FlockFiles` in `unlit/infra/file_lock.py`;
  `wired_app(*, governed: bool)` and `DATA` in `tests/fakes/edges.py`.
- Produces (cards 1.6-1.8 rely on these exact names):
  - `unlit.modules.resources.contract.NEW_PLACE: int = 0`
  - `ResourcesPorts.line: SlotLine` (last field), filled by `_resources` in `unlit/bootstrap/app.py`
  - `LineService(line: SlotLine)` with `standing(kind: SlotKind, place: int | None) -> tuple[int, int]`,
    `refused(kind: SlotKind, place: int | None, reason: str) -> int | None`, `leave(place: int | None) -> bool`,
    `fault(kind: SlotKind) -> str | None`

- [ ] **Step 1: Check where the new files go**

Run:
```bash
uv run xarch where tests/modules/resources/application/services/test_line_service.py
uv run xarch where unlit/modules/resources/application/services/line_service.py
```
Expected: the test is "test, integration tier", mirroring `application/services/` in module `resources`, may import
`application/services/`, `contract/`, `bootstrap/` and `tests/fakes/`; the service is `application/services/`,
may import `application/ports/`, `domain/`, `contract/`. If either says otherwise, stop and report.

- [ ] **Step 2: Write the failing tests**

Create the empty file `tests/modules/resources/application/services/__init__.py` (zero bytes):

```bash
: > tests/modules/resources/application/services/__init__.py
```

Create `tests/modules/resources/application/services/test_line_service.py` with exactly this content:

```python
"""The places of this process in the slot line, kept by `LineService` over the line `bootstrap/` wires."""
from tests.fakes.edges import DATA, wired_app
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.contract import NEW_PLACE

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def line() -> SlotLine:
    """The line of a new program as `bootstrap/` wires it, the governor on: a process of its own."""
    return wired_app(governed=True).ports.resources.line


def service() -> LineService:
    """A `LineService` over the line of a new program: a process of its own."""
    return LineService(line())


def test_a_step_that_names_no_place_stands_nowhere_and_touches_no_file():
    places = service()

    assert places.standing("gate", None) == (0, 0)
    assert places.refused("gate", None, "limit") is None
    assert places.leave(None) is False
    assert not (GOVERNOR / "line").exists()
    assert places.fault("gate") is None


def test_a_first_refusal_gives_a_place_and_a_ticket_others_see():
    place = service().refused("gate", NEW_PLACE, "limit")
    other = line()

    assert place is not None and place >= 1
    assert other.ahead("gate", None) == 1
    assert other.ahead("agent", None) == 0


def test_a_place_sees_only_those_refused_before_it():
    first, second = service(), service()
    a = first.refused("gate", NEW_PLACE, "limit")
    b = second.refused("gate", NEW_PLACE, "limit")

    assert first.standing("gate", a) == (0, 0)
    assert second.standing("gate", b) == (1, 0)
    assert service().standing("gate", NEW_PLACE) == (2, 0)


def test_a_place_is_kept_from_ask_to_ask():
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    assert places.refused("gate", place, "memory") == place
    assert places.refused("gate", place, "memory") == place
    assert line().ahead("gate", None) == 1


def test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again():
    places = service()
    place = places.refused("gate", NEW_PLACE, "line")
    places.refused("gate", place, "line")
    places.refused("gate", place, "line")

    assert places.standing("gate", place) == (0, 3)
    places.refused("gate", place, "limit")
    assert places.standing("gate", place) == (0, 0)


def test_the_count_starts_again_when_the_number_ahead_falls():
    x, y, z = service(), service(), service()
    x_place = x.refused("gate", NEW_PLACE, "limit")
    y.refused("gate", NEW_PLACE, "limit")
    place = z.refused("gate", NEW_PLACE, "limit")

    assert z.standing("gate", place) == (2, 0)
    z.refused("gate", place, "line")
    assert z.standing("gate", place) == (2, 1)
    assert x.leave(x_place) is True
    assert z.standing("gate", place) == (1, 0)


def test_a_place_left_holds_nobody_back_and_leaving_twice_changes_nothing():
    first, second = service(), service()
    a = first.refused("gate", NEW_PLACE, "limit")
    b = second.refused("gate", NEW_PLACE, "limit")

    assert first.leave(a) is True
    assert second.standing("gate", b) == (0, 0)
    assert first.leave(a) is False
    assert first.leave(NEW_PLACE) is False
    assert first.leave(999) is False
    assert second.standing("gate", b) == (0, 0)


def test_leaving_a_place_twice_never_drops_a_later_place():
    places = service()
    first = places.refused("gate", NEW_PLACE, "limit")
    places.leave(first)
    second = places.refused("gate", NEW_PLACE, "limit")

    assert second != first
    assert places.leave(first) is False
    assert line().ahead("gate", None) == 1


def test_counting_a_number_not_held_records_no_place():
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.standing("gate", 5) == (0, 0)
    assert places.refused("gate", NEW_PLACE, "limit") == 1
    assert places.refused("gate", 5, "line") == 2
    assert places.standing("gate", 2) == (1, 1)


def test_a_line_that_cannot_be_read_counts_nobody():
    GOVERNOR.mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line").write_text("not a folder")
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate")
    assert places.fault("agent") is None
    place = places.refused("gate", NEW_PLACE, "limit")
    assert isinstance(place, int)
    assert places.standing("gate", place) == (0, 0)

    (GOVERNOR / "line").unlink()
    assert places.standing("gate", place) == (0, 0)
    assert places.fault("gate") is None


def test_a_place_taken_while_the_line_was_broken_is_left_without_a_ticket():
    GOVERNOR.mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line").write_text("not a folder")
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    (GOVERNOR / "line").unlink()
    assert places.leave(place) is True
    assert places.leave(place) is False
    assert line().ahead("gate", None) == 0


def test_a_count_that_works_clears_only_its_own_class_s_fault():
    (GOVERNOR / "line").mkdir(parents=True)
    (GOVERNOR / "line" / "agent").write_text("not a folder")
    places = service()

    assert places.standing("agent", NEW_PLACE) == (0, 0)
    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate") is None
    assert places.fault("agent")
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/services/test_line_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.resources.application.services.line_service'`
(or `ImportError: cannot import name 'NEW_PLACE'`).

- [ ] **Step 4: Add `NEW_PLACE` to the contract**

In `unlit/modules/resources/contract/commands.py`, directly after the `SlotKind` docstring line
(`"""The two classes of slot: an agent step and a gate (verification) step."""`), insert:

```python

NEW_PLACE = 0
"""The place an ask names when it has none yet and wants one when it is refused."""
```

so the file reads:

```python
from dataclasses import dataclass
from typing import Literal

SlotKind = Literal["agent", "gate"]
"""The two classes of slot: an agent step and a gate (verification) step."""

NEW_PLACE = 0
"""The place an ask names when it has none yet and wants one when it is refused."""


@dataclass(frozen=True)
class ShowResources:
    pass
```

(the rest of the file unchanged). In `unlit/modules/resources/contract/__init__.py` replace the first line

```python
from unlit.modules.resources.contract.commands import ClaimSlot, ReleaseSlot, ShowResources, SlotKind
```

with

```python
from unlit.modules.resources.contract.commands import NEW_PLACE, ClaimSlot, ReleaseSlot, ShowResources, SlotKind
```

and in `__all__` replace

```python
    "ClaimSlot",
    "ReleaseSlot",
```

with

```python
    "ClaimSlot",
    "NEW_PLACE",
    "ReleaseSlot",
```

- [ ] **Step 5: Wire `ResourcesPorts.line`**

In `unlit/bootstrap/ports.py`, after the line
`from unlit.modules.resources.application.ports.slot_files import SlotFiles` insert

```python
from unlit.modules.resources.application.ports.slot_line import SlotLine
```

and change `ResourcesPorts` to:

```python
class ResourcesPorts:
    """The adapters the resources module's services run on, one object each: the very objects they hold."""

    reader: HostReader
    machine_file: MachineFile
    step_costs: StepCosts
    slots: SlotFiles
    line: SlotLine
```

In `unlit/bootstrap/app.py`, after the line
`from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles` insert

```python
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
```

and in `_resources` change the `ResourcesPorts(...)` call to:

```python
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
        step_costs=RunstoreStepCosts(runstore),
        slots=FlockSlotFiles(settings.data_dir / "governor" / "slots", FlockFiles()),
        line=FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles()),
    )
```

The `GovernorService(...)` and `ResourcesController(...)` calls stay as they are.

- [ ] **Step 6: Write `LineService`**

Create `unlit/modules/resources/application/services/line_service.py` with exactly this content:

```python
import contextlib
import threading

from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable
from unlit.modules.resources.domain.limits import SlotKind


class _Place:
    """A place this process holds: its class, its ticket (`None` while it has none), how many `line` refusals it took
    in a row, and how many stood ahead of it at its last count (`None` until it was counted once)."""

    def __init__(self, kind: SlotKind) -> None:
        self.kind = kind
        self.ticket: int | None = None
        self.passes = 0
        self.ahead: int | None = None


class LineService:
    """The places of this process in the line of each class: a place is a number this process gave, from 1, never given
    twice, held from the `refused` that gave it until `leave` or a give-up forgets it. `standing` and `refused` are
    called under the class's gate lock, `leave` and `fault` at any time. No method raises."""

    def __init__(self, line: SlotLine) -> None:
        """Calls no method of `line`."""
        self._line = line
        self._lock = threading.Lock()
        self._places: dict[int, _Place] = {}
        self._next = 1
        self._faults: dict[SlotKind, str | None] = {}

    def standing(self, kind: SlotKind, place: int | None) -> tuple[int, int]:
        """`(ahead, passes)`: `(0, 0)`, touching no file, for `None`. For a held place, the number of live tickets of
        `kind` ahead of its ticket (every one when it has none) and its count of `line` refusals, made 0 first when
        that number is lower than at its last count; the number is remembered. For `NEW_PLACE` or a number not held,
        every live ticket of `kind` and 0, recording nothing. A count that works clears the fault of `kind`. On any
        error `(0, 0)`, the fault of `kind` set, the place kept."""
        try:
            if place is None:
                return (0, 0)
            with self._lock:
                held = self._places.get(place)
                ticket = None if held is None else held.ticket
            ahead = self._line.ahead(kind, ticket)
            with self._lock:
                self._faults[kind] = None
                held = self._places.get(place)
                if held is None:
                    return (ahead, 0)
                if held.ahead is not None and ahead < held.ahead:
                    held.passes = 0
                held.ahead = ahead
                return (ahead, held.passes)
        except Exception as error:
            self._note(kind, error)
            return (0, 0)

    def refused(self, kind: SlotKind, place: int | None, reason: str) -> int | None:
        """The place of an ask of `kind` refused for `reason`: `None`, recording nothing, for `None`; the same number
        for a held place; a new place of `kind` for `NEW_PLACE` or a number not held. A place without a ticket asks
        the line for one once; when the line cannot give it the place stays without one and the fault of `kind` is
        set. Its count becomes one more for `"line"` and 0 for any other reason. On any other error the place is
        given up (forgotten, its ticket dropped), the fault of `kind` is set, and the answer is `None`."""
        worked: int | None = None
        taken: int | None = None
        try:
            if place is None:
                return None
            with self._lock:
                number = place
                if number not in self._places:
                    number = self._next
                    self._next += 1
                    self._places[number] = _Place(kind)
                worked = number
                held = self._places[number]
                missing = held.ticket is None
            if missing:
                try:
                    taken = self._line.take(kind)
                except SlotLineUnavailable as error:
                    self._note(kind, error)
            with self._lock:
                if taken is not None:
                    held.ticket = taken
                held.passes = held.passes + 1 if reason == "line" else 0
            return number
        except Exception as error:
            self._give_up(kind, worked, taken)
            self._note(kind, error)
            return None

    def leave(self, place: int | None) -> bool:
        """Forget a held place and drop its ticket when it has one: `True`. `False`, changing nothing and asking the
        line nothing, for `None`, `NEW_PLACE` or a number not held; `False` on any error."""
        try:
            if place is None:
                return False
            with self._lock:
                held = self._places.pop(place, None)
            if held is None:
                return False
            if held.ticket is not None:
                self._line.drop(held.kind, held.ticket)
            return True
        except Exception:
            return False

    def fault(self, kind: SlotKind) -> str | None:
        """The text of the last failure of the line of `kind`: `str(error)` for `SlotLineUnavailable`, else
        `"<type>: <text>"`. `None` when its last count worked and no `take` failed since, and on any error."""
        try:
            with self._lock:
                return self._faults.get(kind)
        except Exception:
            return None

    def _note(self, kind: SlotKind, error: Exception) -> None:
        with contextlib.suppress(Exception):
            text = str(error) if isinstance(error, SlotLineUnavailable) else f"{type(error).__name__}: {error}"
            with self._lock:
                self._faults[kind] = text

    def _give_up(self, kind: SlotKind, place: int | None, taken: int | None) -> None:
        with contextlib.suppress(Exception):
            held: _Place | None = None
            with contextlib.suppress(Exception):
                with self._lock:
                    held = None if place is None else self._places.pop(place, None)
            ticket = taken if held is None or held.ticket is None else held.ticket
            if ticket is not None:
                with contextlib.suppress(Exception):
                    self._line.drop(kind if held is None else held.kind, ticket)
```

Check by eye before going on: every call of `self._line` and of `self._note`/`self._give_up` is outside every
`with self._lock:` block (Review Focus 3).

- [ ] **Step 7: Run the tests to verify they pass**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/resources/application/services/test_line_service.py tests/modules/resources/application/test_claim_slot.py
```
Expected: all pass (12 new tests plus the existing `test_claim_slot.py` tests). If an existing test fails, stop and
report (spec §6).

- [ ] **Step 8: Lint and architecture check**

Run:
```bash
uv run ruff check
uv run xarch check --strict
```
Expected: both clean. If `ruff` reports import order (`I001`), run `uv run ruff check --fix` on the named files only
and re-run.

**The one way out (spec §3.2):** if `uv run xarch check --strict` refuses `LineService` because `bootstrap/` does not
build it, and only then, change `unlit/bootstrap/app.py` like this and nothing else in `bootstrap/`:
after the line
`from unlit.modules.resources.application.services.governor_service import GovernorService` insert

```python
from unlit.modules.resources.application.services.line_service import LineService
```

and in `_resources`, directly after the closing `)` of `ports = ResourcesPorts(...)`, insert

```python

    LineService(ports.line)
```

Re-run `uv run ruff check` and `uv run xarch check --strict`, and say in the result note that `_resources` builds an
unused `LineService(ports.line)` for the check and that card 1.7 hands it to the governor. Any other refusal of
`xarch check` that asks for a change outside this task's files: stop and report.

- [ ] **Step 9: Check the size**

Run: `git diff -M --numstat HEAD; git status --short`
Expected: the sum of added plus removed lines over the files of this task (new files counted in full) is at most 350.
Past 350: move the two tests named in Global Constraints ("Size") to card 1.6 and say so in the result note.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/resources/contract/commands.py unlit/modules/resources/contract/__init__.py unlit/bootstrap/ports.py unlit/bootstrap/app.py unlit/modules/resources/application/services/line_service.py tests/modules/resources/application/services/__init__.py tests/modules/resources/application/services/test_line_service.py
git commit -m "feat(resources): LineService keeps the places of this process over the wired FlockSlotLine

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- 3.1 `NEW_PLACE`: Step 4 (constant, docstring, import, `__all__`; `ClaimSlot` untouched).
- 3.2 wiring: Step 5 (`ResourcesPorts.line` last field, `FlockSlotLine(settings.data_dir / "governor" / "line",
  FlockFiles())`; building opens nothing, pinned by the first test's `not (GOVERNOR / "line").exists()`); the one way
  out is Step 8.
- 3.3 `LineService`: Step 6, signatures exactly as the spec; `standing` table rows → tests 1, 3, 6, 9 (`NEW_PLACE`
  and a number not held); D4 reset → test 6; first count keeps the count → test 5; `refused` once-`take`, kept place,
  new place from the counter → tests 2, 4, 8, 9; `SlotLineUnavailable` from `take` is no defect → tests 10, 11;
  count rules → test 5; `leave` → tests 7, 8, 11; `fault` per class and cleared only by a count that works → tests
  10, 12; give-up path and other-error paths: code in Step 6, tests in card 1.6 (spec §5).
- §4 test table: all nine named tests present with the spec's names; three added for Review Focus 2, 4, 5.
- §6 stops and size: Steps 7, 8, 9.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text b90d1477 -->
