# 1.5 resources: the places of this process (plan card 5)

Card `828f0040`, milestone "slot line" (`ca745332`), Plan-Key `slot-line/places`.

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Parent plan:
`docs/superpowers/plans/2026-12-29-slot-line.md` on the same branch, "Card 5" (line 226) and "Rules for every card"
(lines 17-39). Citations below are `design:<line>` and `plan:<line>` in those files. Where this spec and the design
differ, the card (and so this spec) is right.

## 1. Goal

`LineService` keeps the places of this process: per waiting step a number this process gave it, the step's ticket in
the class's line, how many `line` refusals it took in a row and how many stood ahead of it at its last count. It is
built over the real `FlockSlotLine` as `bootstrap/` wires it. **No use case calls it yet**: `GovernorService` and
`ResourcesController` do not change, and no claim, command or result names a place in this card (design:363-370,
L8 at design:34).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| L3: no error of the line, and no mistake in its code, reaches the step. | design:29, design:227-229 |
| L6: no clock. Order from a counter, the bound from a count of asks. Nothing in the service reads a time. | design:33 |
| L7: one place per wait, given up on every way the wait ends (this card: `leave` and the give-up in `refused`). | design:34, D6 design:84-89 |
| L8: a claim that names no place touches no file of the line (`place=None` here). | design:34 |
| L9: both classes, `agent` and `gate`, each with its own line and its own fault. | design:36 |
| D4: the count of a place becomes 0 when the number ahead of it falls. | design:67-71 |
| D7: a place is a counter of the process, from 1, never used twice; `NEW_PLACE = 0` asks for one; a place may exist without a ticket and is still counted. | design:90-97 |
| D12: per class, the text of the line's last failure; `str(SlotLineUnavailable)` or `<type>: <text>`. | design:113-117 |
| 4.3: `take`/`ahead` only under the class's gate lock, `drop` at any time; `drop` never raises. | design:189-219 |
| 4.4: the four methods, their answers and the lock rule. | design:221-258 |
| 4.8: `ResourcesPorts.line`, `FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())`. | design:363-370 |
| Plan rules: real code, no fake or stand-in for `SlotLine`; no existing test edited; listed files never changed. | plan:17-39 |

## 3. Observable behavior

### 3.1 `NEW_PLACE`

`unlit/modules/resources/contract/commands.py` defines `NEW_PLACE = 0` with a docstring: the place an ask names
when it has none yet and wants one when it is refused. `unlit/modules/resources/contract/__init__.py` imports it
and lists it in `__all__`. `ClaimSlot` does **not** gain a `place` field in this card.

### 3.2 Wiring

- `unlit/bootstrap/ports.py`: `ResourcesPorts` gains `line: SlotLine` as its last field (after `slots`); `SlotLine`
  is imported from `unlit.modules.resources.application.ports.slot_line`.
- `unlit/bootstrap/app.py`, function `_resources` (find it and the imports by name; the file changed after the
  design was written): `ResourcesPorts(..., line=FlockSlotLine(settings.data_dir / "governor" / "line",
  FlockFiles()))`; `FlockSlotLine` is imported from `unlit.modules.resources.adapters.flock_slot_line`.
- Building the app opens nothing and creates no folder (the adapter's contract, design:209-211). The
  `GovernorService(...)` and `ResourcesController(...)` calls are unchanged.
- **The one way out:** if `uv run xarch check --strict` refuses `LineService` because `bootstrap/` does not build it,
  `_resources` builds `LineService(ports.line)` (the object unused) and the result note says so; card 1.7 hands it
  to the governor. No other change to `bootstrap/` is allowed for it.

### 3.3 `LineService`

`unlit/modules/resources/application/services/line_service.py`, signatures exactly:

```python
class LineService:
    def __init__(self, line: SlotLine) -> None: ...
    def standing(self, kind: SlotKind, place: int | None) -> tuple[int, int]: ...
    def refused(self, kind: SlotKind, place: int | None, reason: str) -> int | None: ...
    def leave(self, place: int | None) -> bool: ...
    def fault(self, kind: SlotKind) -> str | None: ...
```

Building it calls no method of `line`. State: a `threading.Lock`; a place counter starting at 1, never reused; per
place its class, its ticket (`int | None`), its count, and the number ahead at its last count (none until `standing`
counted it once); per class the fault text (`None` at start).

A place is "held" from the `refused` that gave it until `leave` or a give-up forgets it.

**`standing(kind, place) -> (ahead, passes)`**

| Input | Port call | Answer |
|---|---|---|
| `place=None` | none; no file or folder is touched | `(0, 0)` |
| a held place with a ticket | `line.ahead(kind, ticket)` | `(n, count)` |
| a held place without a ticket | `line.ahead(kind, None)` | `(n, count)` |
| `NEW_PLACE`, or a number not held | `line.ahead(kind, None)` | `(n, 0)`; nothing is recorded |

For a held place: when `n` is lower than the number remembered at its last count, its count becomes 0 first; then
`n` is remembered. A first count (nothing remembered) keeps the count. A count that works sets the class's fault to
`None`. Any error: `(0, 0)`; the class's fault becomes `str(error)` for `SlotLineUnavailable`, else
`f"{type(error).__name__}: {error}"` (e.g. `RuntimeError: boom`); the place is kept.

**`refused(kind, place, reason) -> int | None`**

- `place=None`: `None`, no port call, nothing recorded.
- `NEW_PLACE` or a number not held: a new place (the next counter value) of class `kind`, no ticket, count 0.
- A held place: that same number.
- Then, if the place has no ticket, `line.take(kind)` is called **once** in this call. A `SlotLineUnavailable` from it
  is no defect: the place stays without a ticket, the class's fault becomes the error's text, and the call goes on.
- Then the count becomes `count + 1` for `reason == "line"`, 0 for any other reason.
- Answer: the place's number.
- Any other error: the place this call worked on (new or named) is given up: forgotten, and its ticket dropped through
  `line.drop`, each step ignoring a further error; the class's fault becomes `<type>: <text>`; answer `None`.

**`leave(place) -> bool`**: a held place is forgotten and, when it has a ticket, `line.drop(its class, ticket)` is
called: `True`. `False`, changing nothing and calling no port, for `None`, `NEW_PLACE` or a number not held (so a
place left twice, or a number named after it was left, never touches another place). `False` on any error.

**`fault(kind) -> str | None`**: the class's last failure text; `None` when its last count worked and no `take`
failed since. A successful `take` does not clear it; only a count that works does. `None` on any error.

**No method raises.** The whole body of each method is in one `try`; `except Exception` answers `(0, 0)`, `None`,
`False`, `None` respectively.

**The lock.** The `threading.Lock` guards the service's own dictionaries and counter only. No call of the port and
no call of another method of the class is made while it is held; the clean-up of an `except` (the give-up's `drop`)
runs after it was released. The class docstring says: `standing` and `refused` are called under the class's gate
lock, `leave` and `fault` at any time; and that no method raises.

Docstrings state the contract only (CLAUDE.md, "Rules for every card"). No `#` comments.

## 4. Tests

One new file, `tests/modules/resources/application/services/test_line_service.py`, plus an empty
`tests/modules/resources/application/services/__init__.py`. Tier: **integration** (`uv run xarch where` names this
path "integration tier", mirroring `application/services/`), because the service runs over the real `FlockSlotLine`
wired by `bootstrap/` with real `flock` files in the sandbox; the line is no edge, so a unit test with a fake would
prove the fake (plan:27-29). The service is built in each test as
`LineService(wired_app(governed=True).ports.resources.line)` (`tests/fakes/edges.py`); two `wired_app` objects on the
one sandbox stand for two processes (an `flock` through another open file description is held against this one).
The autouse fixture of `tests/modules/resources/application/conftest.py` empties the sandbox. `GOVERNOR = DATA /
"unlit" / "governor"` as in `test_claim_slot.py`. These are tests of one service, not of a use case: each is a plain
function; no `monkeypatch` is needed in this card. Class `gate` unless noted.

| Test | Given / when / then |
|---|---|
| `test_a_step_that_names_no_place_stands_nowhere_and_touches_no_file` | `standing(gate, None) == (0, 0)`, `refused(gate, None, "limit") is None`, `leave(None) is False`; `GOVERNOR / "line"` does not exist; `fault("gate") is None`. |
| `test_a_first_refusal_gives_a_place_and_a_ticket_others_see` | `refused(gate, NEW_PLACE, "limit")` answers a number `>= 1`; a second app's `ports.resources.line.ahead("gate", None) == 1`; its `ahead("agent", None) == 0` (L9). |
| `test_a_place_sees_only_those_refused_before_it` | app A, then app B, each `refused(gate, NEW_PLACE, "limit")`; A's `standing(gate, a) == (0, 0)`, B's `standing(gate, b) == (1, 0)`; `standing(gate, NEW_PLACE)` on a third service `== (2, 0)`. |
| `test_a_place_is_kept_from_ask_to_ask` | `p = refused(gate, NEW_PLACE, "limit")`; `refused(gate, p, "memory") == p` twice; another app still sees exactly 1 ahead (no second ticket). |
| `test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again` | `refused(..., "line")` three times on one place: `standing` answers `(0, 3)`; then `refused(..., "limit")`: `(0, 0)`. |
| `test_the_count_starts_again_when_the_number_ahead_falls` | apps X and Y take places; Z: `p = refused(gate, NEW_PLACE, "limit")`; twice `standing(gate, p)` then `refused(gate, p, "line")` (answers `(2, 0)`, then `(2, 1)`); X `leave`s; `standing(gate, p) == (1, 0)`. |
| `test_a_place_left_holds_nobody_back_and_leaving_twice_changes_nothing` | A and B take places; `A.leave(a) is True`; `B.standing(gate, b) == (0, 0)`; `A.leave(a) is False`; `A.leave(NEW_PLACE) is False`; `A.leave(999) is False`; B still `(0, 0)`. |
| `test_leaving_a_place_twice_never_drops_a_later_place` | `p1 = refused(gate, NEW_PLACE, ...)`; `leave(p1)`; `p2 = refused(gate, NEW_PLACE, ...)`; `p2 != p1`; `leave(p1) is False`; another app sees 1 ahead. |
| `test_a_line_that_cannot_be_read_counts_nobody` | a file written at `GOVERNOR / "line"`; `standing(gate, NEW_PLACE) == (0, 0)` and `fault("gate")` is a non-empty text, `fault("agent") is None`; `p = refused(gate, NEW_PLACE, "limit")` is an int (place kept without a ticket); `standing(gate, p) == (0, 0)`; nothing raised. Then the file removed: `standing(gate, p) == (0, 0)` and `fault("gate") is None` (a count that works clears it). |

Run inside a step only:
`uv run pytest -q tests/modules/resources/application/services/test_line_service.py tests/modules/resources/application/test_claim_slot.py`,
`uv run ruff check`, `uv run xarch check --strict`. The verify step runs the gates.

## 5. Out of scope

- The claim and the governor: `ClaimSlot.place`, `SlotWithheld.place`, the reason `line`, the fault suffix (card 1.7).
- `LeaveLine` and leaving through the controller (card 1.8).
- Every other fault test: `monkeypatch`ed `take`/`ahead`/`drop` raising other errors, the give-up path of `refused`,
  `leave` and `fault` on error (card 1.6). The code for them is in this card; their tests are not.
- The grant formula, `LINE_PATIENCE`, the step's wait (`SlotWaitService`), `unlit status` (other cards).
- A place named with a class other than the one it was given for: callers never do it; this card fixes no behavior
  for it.
- Not changed: `GovernorService`, `ResourcesController`, `flock_slot_line.py`, every file listed at plan:33-37, every
  existing test, `pyproject.toml`, `uv.lock`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/fakes/`.

## 6. Stops and size

- Stop and say so if an existing test fails, or if a fix of `xarch check` asks for a change outside the card's files
  (the one allowed way out is 3.2's).
- About 195 changed lines by `git diff -M --numstat`, specs and plans not counted. Past 350: stop; the split moves
  `test_each_line_refusal_in_a_row_...` and `test_the_count_starts_again_...` to card 1.6, and the note says so.

## 7. For the planner

### Global Constraints

- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No fake, mock or stand-in class for `SlotLine`; nothing added to `tests/fakes/`.
- No test sleeps, reads the wall clock, or writes outside the sandbox / `tmp_path`; never set `TMPDIR`.
- No existing test edited; `GovernorService` and `ResourcesController` unchanged.
- No new event kind, command, option, exit code, or `runs.db` shape; no version bump.
- Run `uv run xarch where <path>` before creating each file.
- Write no at sign before a name in a comment, a commit message or a test text.

### Review Focus

- A held place whose first `standing` comes after several `refused("line")`: no number remembered yet, so the count
  must be kept, not reset (the "none until counted once" rule).
- `leave` of a place without a ticket (taken while the line was broken): `True`, no `drop` call, no error.
- The give-up `drop` in `refused` must run after the lock is released; a `drop` inside the lock is a review reject.
- Faults per class: a broken `gate` line must not set or clear the `agent` fault.
- `standing(kind, NEW_PLACE)` and `standing` of an unknown number must record nothing (a later `refused` with that
  number still gives a fresh place from the counter).
