# The slot line: design

Date: 2026-12-29. Status: design, not built. Built after run lb3 has landed on `dev`.
Plan: `docs/superpowers/plans/2026-12-29-slot-line.md`.

It reverses "No queue" (section 8.8) and open question 9 of
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`. Everything else of that design stands.

## 1. Goal

Decided by the owner on 2026-12-29: a free slot of the governor goes to the step that has waited longest for one of
its kind, across all projects and runs on the machine.

Today a withheld step asks again every 5 seconds and whoever asks first after a slot is free gets it. On 2026-12-29,
07:00Z to 10:25Z, all five waits of 20 minutes or more had been overtaken (up to 5 times each); given in order, the
longest wait falls from 43 to 22 minutes. Order shares the waiting; it does not make it less.

**Can it be made safe at a reasonable size? Yes.** The line is one extra veto on top of the three checks of today,
with a bound on how long the veto can last. It cannot grant what today's checks refuse, so it cannot raise a limit.
Every error in it ends in today's behaviour (no order), never in a failed step or a wait without end. The price is
about 330 lines of code and about 1,100 lines of tests, in 9 cards and one card of documentation.

## 2. Requirements

| Id | Requirement |
|---|---|
| L1 | Order. A free slot of a class goes to the waiting step that was refused first, when the three checks of today let that step start. |
| L2 | Never above the limit. A claim is granted only when today's three checks (limit, memory, project ceiling) grant it. The line only adds refusals. |
| L3 | Never a failed step. No error of the line, and no mistake in its code, reaches the step. The claim is then decided as if there were no line. |
| L4 | Bounded. A step is refused for the line at most `min(2 x places ahead, 12)` asks in a row; the next ask ignores the line. So the line holds no step back longer than about one minute, whatever is wrong with the waiters ahead. |
| L5 | A dead waiter costs nothing: its place is gone at the next ask that counts it. |
| L6 | No clock. Order comes from a counter, the bound from a count of asks. Nothing in the line reads a time. |
| L7 | One place per wait, given up on every way the wait can end: a grant, a stop, an error, the death of the process. |
| L8 | A claim that names no place is decided exactly as today and touches no file of the line. |
| L9 | Both classes, `agent` and `gate`, each with its own line. |
| L10 | When the slot locks cannot be taken, the governor decides inside the process as today and ignores the line. With `UNLIT_RESOURCES=off` nothing of the line is read or written. |
| L11 | Nothing stored in `runs.db` changes shape. No new command, option, event kind or exit code. New and visible: the reason `line` in the existing waiting text, and the folder `<data dir>/governor/line/`. |
| L12 | A forked child holds no place of its parent; a started program inherits none. |
| L13 | The verification of a merged base and of the integrated branch waits in the same line. |
| L14 | Order holds inside one run under its project ceiling too. |

## 3. Decisions

**D1. The basis is the review's rule: numbered `flock` tickets and a bounded yield counted in asks.** The draft's
20-second renewal and its "not counted" mark are dropped. I found the rule sound: it needs no clock (L6), it covers
the frozen, the capped and the lower-limit waiter with one mechanism, and its worst case is seconds. I add three
things to it: a cap of 12 asks (D4), the count of the asker's own places ahead (D5), and a place that works without a
ticket (D7).
Rejected: renewal by time (no safe clock: a clock set back, a suspend, a slow waiter, see review H6); a mark "not
counted" on a ticket (state another process must trust; a `LOCK_SH`/`LOCK_EX` mark is possible but clever, and a
mistake in it is silent).

**D2. One grant formula, a pure function, section 4.2.** The reasons are checked in this order: `limit`, `memory`,
`project ceiling`, `line`. The first three are today's, word for word. `line` comes last, so a step is told `line`
only when it could start if nobody were ahead. Rejected: `line` first (it would hide the real cause, and the yield
would count asks made while the slots were full, which proves nothing about the waiters ahead).

**D3. The line never grants.** The formula returns "start" only when the three checks pass. The yield lifts the
`line` veto alone. This is the whole safety argument for L2, and one test checks it over every combination of small
inputs.

**D4. The yield: 2 asks per place ahead, at most 12.** A healthy waiter ahead takes a free slot at its next ask,
within one poll (5 s). Two asks give it twice that. The factor per place keeps the order among the steps behind a
stuck one: the second behind it yields 10 seconds after the first, who has taken the slot by then. The cap gives one
plain bound (L4): 12 asks, about a minute. Past the cap, order among steps far behind many stuck waiters is lost.
Both numbers are constants, first values.

**D5. A capped waiter keeps its place; the asker's own places ahead count against its project ceiling.** One rule
for the life of a place (D6), no special case. A step of another run behind a capped waiter yields after two asks,
and only when free slots are not more than the places ahead. Inside one run, a step whose own run has earlier places
is told `line` when `held + own places ahead >= ceiling`, so the earlier step of the run gets the run's free slot
(L14).
Rejected: a capped claim holds no place. It costs nothing to others, but inside a run the order is then the order of
the polls again, which is the problem this feature removes.

**D6. The life of a place.** Taken at the first ask that is refused for any reason but `busy`. Kept, with the same
number, at every later ask. Given up: by the governor right after a grant (a slot grant and an in-process grant
alike); by the wait when it ends any other way (`LeaveLine`); by the kernel when the process dies. Section 5 lists
every way. Giving up is closing a descriptor: it needs no lock and cannot fail in a way that matters. The file is
removed later, by the next ask that counts it, under the gate lock.

**D7. An ask names its place by a number this process gave it, as it names a hold.** `ClaimSlot.place`: `None` (no
place, decided as today), `NEW_PLACE` (0: "give me a place when you refuse me") or the place a `SlotWithheld`
answered. A place is a counter of the process, never used twice, so a place left twice or named after it was left
can harm no other. A place can exist without a ticket (a full disk): it then stands behind every ticket, and its
refusals are still counted, so L4 holds for it too.
Rejected: the ticket's number as the name (a number is used again once its file is gone, so a second `leave` could
drop another step's ticket); the thread as the name (hidden state, leaks when a wait ends without a clean-up); a
random id (a new edge port).

**D8. Both classes from the start.** The code path is the same; `gate` only would be a condition more, not a
condition less. Waits for `agent` slots were not measured: this is a decision on symmetry and on the owner's words
("one of its kind"), not on evidence.

**D9. `unlit status` does not show the place.** It would cost a field through two modules, one `phase_upsert` event
per waiter per move of the line, and exact texts in five test files. A reader that counts the line for
`unlit status` would have to probe tickets outside the gate lock, which the design forbids (4.3). The reason `line`
shows in the existing text and says the one thing a watcher must know: a slot is free and this step stands behind
another.

**D10. Fairness is per step, not per run.** Each waiting step has its own place. A run with four lanes can hold
four places. Each attempt of an agent step is a new wait and a new place; so is a step that was paused and resumed.
Per-run fairness would need the run's identity in the governor and a scheduler; nobody asked for it.

**D11. The line is a second adapter, and the slot files are not touched.** `FlockSlotFiles` (the code that counts
and takes slots) and its port do not change by one line. The line's files are handled by a new adapter in its own
folder, called only from inside the `decide` callback, where `SlotFiles.claim` already holds the class's gate lock.
A line error has its own error type and is caught in one service; it can never be read as `SlotLocksUnavailable`
(review H4).
Rejected: tickets inside `FlockSlotFiles.claim` (review's card note). It puts the new, risky code in the same
function as the limit.

## 4. The design

### 4.1 On disk

```
<data dir>/governor/
  slots/<class>/gate.lock, 1.lock, 2.lock ...   unchanged
  samples.ring                                  unchanged
  line/<class>/<n>.lock                         new: one ticket per waiting step
```

A ticket is an empty file `<n>.lock`, `n` a positive decimal number without leading zeros, held with an exclusive
`flock` through a descriptor opened by `FlockFiles.open` (not inherited on `exec`). A ticket is **alive** while a
descriptor holds its lock, **dead** otherwise. The number is `highest file in the folder + 1`, so a new ticket is
above every ticket alive at that moment. Numbers are used again once the folder is empty; that is safe because only
the order among live tickets matters.

**The one rule of the folder: a ticket is created, probed and removed only while the class's gate lock is held.**
So no two processes pick the same number, no prober meets a ticket between its creation and its lock, and no file
is removed while another process may be opening it. Closing one's own ticket needs no lock.

### 4.2 The grant formula

`unlit/modules/resources/application/logic/slot_grant.py`:

```python
LINE_PATIENCE = 2
LINE_PATIENCE_MAX = 12

def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None,
    ahead: int = 0, own_ahead: int = 0, passes: int = 0,
) -> str | None:
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        if running + ahead >= limit or short or (ceiling is not None and held + own_ahead >= ceiling):
            return "line"
    return None
```

- `running`: slots of the class held machine-wide. `limit`: this process's limit of the class. `short`: the newest
  sample's free memory is below the reserve plus the class's cost. `held`: slots of the class this process holds.
  `ceiling`: the project's, `None` for none. All five as today.
- `ahead`: live places ahead of the asker. `own_ahead`: how many of them are this process's. `passes`: how many asks
  in a row this place was answered `line`.
- `None` means "start". With `ahead == 0` the function is today's expression, bit for bit.

The three clauses of `line`:

| Clause | Meaning |
|---|---|
| `running + ahead >= limit` | the free slots are not more than the places ahead |
| `short` | memory is short: only one step may start (the floor), and it is the first in line (review H2) |
| `held + own_ahead >= ceiling` | the run's free slots under its ceiling are not more than its own places ahead (L14) |

| running | limit | short | held | ceiling | ahead | own | passes | verdict | why |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 2 | no | 0 | none | 0 | 0 | 0 | start | as today |
| 2 | 2 | no | 0 | none | 0 | 0 | 0 | `limit` | as today |
| 3 | 1 | no | 0 | none | 2 | 0 | 9 | `limit` | a cut below the running; no yield against the limit |
| 1 | 2 | yes | 0 | none | 0 | 0 | 0 | `memory` | as today |
| 0 | 2 | yes | 0 | none | 0 | 0 | 0 | start | the floor, as today |
| 0 | 4 | no | 1 | 1 | 0 | 0 | 0 | `project ceiling` | as today |
| 2 | 2 | no | 1 | 1 | 0 | 0 | 0 | `limit` | `limit` before `project ceiling`, as today |
| 1 | 2 | no | 0 | none | 1 | 0 | 0 | `line` | one slot free, one step ahead |
| 0 | 2 | no | 0 | none | 1 | 0 | 0 | start | two slots free, one ahead: room for both |
| 0 | 2 | yes | 0 | none | 1 | 0 | 0 | `line` | short memory, none running: the first in line starts, not this one |
| 0 | 4 | no | 0 | 1 | 1 | 1 | 0 | `line` | the run's one slot goes to the run's earlier step |
| 0 | 4 | no | 0 | 1 | 1 | 0 | 0 | start | the one ahead is another run's: room for both |
| 1 | 2 | no | 0 | none | 1 | 0 | 1 | `line` | one yield is not enough |
| 1 | 2 | no | 0 | none | 1 | 0 | 2 | start | refused twice in a row: the one ahead does not take it |
| 1 | 2 | no | 0 | none | 2 | 0 | 3 | `line` | two ahead need four |
| 1 | 2 | no | 0 | none | 9 | 0 | 12 | start | the cap |

### 4.3 The tickets: a port and an adapter

`unlit/modules/resources/application/ports/slot_line.py`:

```python
class SlotLine(Protocol):
    def take(self, kind: SlotKind) -> int: ...
    def ahead(self, kind: SlotKind, ticket: int | None) -> tuple[int, int]: ...
    def drop(self, kind: SlotKind, ticket: int) -> bool: ...
```

- `take`: make the class's folder when missing, create and lock the ticket `highest + 1`, answer its number. Raises
  `SlotLineUnavailable(text)` for any `OSError`, with nothing held.
- `ahead`: `(alive, own)`: the tickets of the class with a number below `ticket` (every ticket for `None`) that are
  alive, and how many of those this instance holds. A ticket of this instance is alive without a probe. Any other
  is opened read-only and probed with a `flock` without waiting: not obtained means alive; obtained means dead, and
  its file is removed. Tickets at or above `ticket` are not opened. `(0, 0)` for a missing folder; creates nothing.
  Raises `SlotLineUnavailable`.
- `drop`: close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
  does not hold. Never raises. The file stays until a later `ahead` removes it.
- `take` and `ahead` are called only under the class's gate lock; `drop` at any time.

`unlit/modules/resources/adapters/flock_slot_line.py`: `FlockSlotLine(folder: Path, flocks: FlockFiles)`. It takes
no lock, opens nothing and makes no folder when built. It registers the same at-fork hook as `FlockSlotFiles`: in a
forked child every ticket descriptor is closed without unlocking and forgotten (L12).

`unlit/modules/resources/domain/errors.py`: `SlotLineUnavailable(text)`, shaped as `SlotLocksUnavailable`.

There is no reader outside the gate lock. A prober that took the lock of a fresh ticket for an instant would make
`take` fail; so `unlit status`, the sampler and `ShowResources` never look into the folder.

### 4.4 The places: `LineService`

`unlit/modules/resources/application/services/line_service.py`. It keeps, per place of this process, the class, the
ticket (or none) and the count of `line` answers in a row. **No method raises**: each catches `Exception`, on
purpose (L3), and answers as if there were no line.

```python
class LineService:
    def __init__(self, line: SlotLine) -> None: ...
    def standing(self, kind: SlotKind, place: int | None) -> tuple[int, int, int]: ...
    def refused(self, kind: SlotKind, place: int | None, reason: str) -> int | None: ...
    def leave(self, place: int | None) -> bool: ...
```

- `standing`: `(ahead, own_ahead, passes)`. `(0, 0, 0)` for `place=None`, touching no file. For a place this service
  holds: `line.ahead(kind, its ticket)` and its count. For `NEW_PLACE`, a place it does not hold, or a place without
  a ticket: every live ticket is ahead, and the count is the place's, 0 for a new one. When the line cannot be read:
  `(0, 0, passes)`.
- `refused`: `None` for `place=None`. Otherwise the place to name at the next ask: the same place, or a new one for
  `NEW_PLACE` or a place it does not hold. A place without a ticket tries `line.take(kind)` once per call and stays
  without one when that fails. The count becomes `count + 1` for the reason `line` and 0 for any other.
- `leave`: forget the place and drop its ticket: `True`; `False`, changing nothing, for `None`, `NEW_PLACE` or a
  place it does not hold.
- `standing` and `refused` are called under the gate lock; `leave` at any time.

### 4.5 The governor

`GovernorService.__init__(machine, slots, sampler, clock, governed, line: LineService)`. Only `_take` and
`_in_process` change.

```python
def _take(self, cmd, limit, short, changes):
    seen: list[tuple[str, int | None]] = []

    def decide(running: int) -> bool:
        ahead, own_ahead, passes = self._line.standing(cmd.kind, cmd.place)
        reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                              ceiling=cmd.ceiling, ahead=ahead, own_ahead=own_ahead, passes=passes)
        if reason is not None:
            seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
        return reason is None

    hold, running = self._slots.claim(cmd.kind, limit, decide)
    if hold is not None:
        self._line.leave(cmd.place)
        return SlotGranted(hold, changes)
    if running is None:
        return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
    reason, place = seen[0]
    return SlotWithheld(limit, running, reason, changes, place)
```

- The place is given up after the slot is held, not before.
- `busy`: nothing was decided, so the place and its count are as they were; a first ask keeps `NEW_PLACE`.
- `_in_process` (the slot locks cannot be taken): decided as today, the line not asked (L10). A grant leaves the
  place; a refusal answers `cmd.place` unchanged.
- `fixed` mode still raises `SlotLocksUnavailable` when the *slots* cannot be locked, as today. An error of the
  *line* never does.
- `view`, `release`, the sampler, the limits, the memory check, the fallback: not touched.

### 4.6 The contract

```python
NEW_PLACE = 0

@dataclass(frozen=True)
class ClaimSlot:
    kind: SlotKind
    ceiling: int | None = None
    place: int | None = None

@dataclass(frozen=True)
class SlotWithheld:
    limit: int
    running: int
    reason: str
    changes: tuple[LimitChanged, ...] = ()
    place: int | None = None

@dataclass(frozen=True)
class LeaveLine:
    place: int

@dataclass(frozen=True)
class LineLeft:
    """The place is given up, or there was none."""

LeaveLineResult = LineLeft
```

`ResourcesController.leave(cmd: LeaveLine) -> LeaveLineResult`. `SlotGranted`, `ReleaseSlot` and `ShowResources` do
not change. `SlotWithheld.reason` gains the value `"line"`.

### 4.7 The step's wait

- `workflow/domain/slots.py`: `NEW_PLACE = 0`; `SlotAnswer.place: int | None = None` (the place to name at the next
  ask; `None` for a grant).
- `StepSlots.claim(kind, ceiling, place: int | None = None) -> SlotAnswer` and `StepSlots.leave(place: int) -> None`.
  `ResourcesStepSlots` passes the place through both ways and sends one `LeaveLine`.
- `SlotWaitService._claim` names `NEW_PLACE` at its first ask and the answered place at each later one, and leaves
  the place in a `finally` when it is not `None` and not `NEW_PLACE`:

```python
place: int | None = NEW_PLACE
try:
    while True:
        answer = self._slots.claim(kind, ceiling, place)
        place = answer.place
        ...                      # as today: notices, waiting(None), return on a grant,
        ...                      # the text, the stop, the sleep
finally:
    if place:
        self._slots.leave(place)
```

`SuiteVerdictService.judge` already waits through `holding`, so L13 needs no code. The waiting text is unchanged;
its reason can now read `line`: `waiting for a gate slot: 1 running, limit 2 (line)`.

### 4.8 Wiring

`unlit/bootstrap/ports.py`: `ResourcesPorts.line: SlotLine`. `unlit/bootstrap/app.py`, function `_resources`:
`line=FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())`, one `LineService(ports.line)` handed to
the governor and to the controller.

The line is live in a run only from the card that makes `SlotWaitService` name a place (card 8). Until then every
claim names none and is decided as today (L8). Reverting that one card switches the line off.

## 5. Every scenario

Polls are 5 s apart. "A, B, C" are waiting steps in the order of their places.

| # | Scenario | What happens |
|---|---|---|
| 1 | A slot is free, nobody waits | Granted at the first ask. No ticket, no folder made. |
| 2 | Slots full, a step asks | `limit`; it takes a place. Same place at every later ask. |
| 3 | One slot frees; C asks before A | C: `line`. B: `line`. A: granted at its next ask, at most 5 s after the slot was free. Then B and C read `limit` again. |
| 4 | Two slots free at once | A and B are both granted at their next ask, in any order of asking; C: `line`. |
| 5 | A step arrives while a slot is free and others wait | `line`; it takes a place behind them. |
| 6 | A is granted | Its place is given up after the slot is held. B is first. |
| 7 | A is paused or canceled while it waits | The wait leaves the place. B is first at its next ask. |
| 8 | A's wait ends by an error (journal busy, lease lost, a refused claim, an interrupt) | Same as 7: the `finally` leaves the place. |
| 9 | A's process is killed | The kernel frees the ticket; the next ask that counts it removes the file. B is first at its next ask. |
| 10 | A's process is frozen (`SIGSTOP`, hung) | B is refused `line` twice, then granted: about 10 s idle per grant. C would need four. A keeps its place for when it wakes. |
| 11 | A is capped by its project ceiling, B is another run's | If two or more slots are free, B is granted at once. If one: as 10. |
| 12 | A and B are steps of one run with a ceiling of 1; the run's slot frees; B asks first | B: `line` (its own run's place is ahead). A: granted. |
| 13 | A's process has a lower limit than B's (another temp folder, another machine file read) | A reads `limit`, B reads `line` twice, then is granted. |
| 14 | Memory is short, nothing runs | A is granted (the floor). B: `line`, then `memory` once A runs. |
| 15 | The gate lock is held by another claim | `busy` as today. The place and its count are unchanged. A first ask gets no place until its next ask. |
| 16 | The slot locks cannot be taken (`adaptive`) | In-process as today; the line is ignored. A grant leaves a place held from before. |
| 17 | The line's folder cannot be read or written | The claim is decided as without a line. No step fails. |
| 18 | A claim names no place (a test, any caller that does not wait) | As today. No file of the line is touched. |
| 19 | A claim names a place this process does not hold | It is a new place, at the back. |
| 20 | `leave` twice, or for a place never given | Nothing happens. |
| 21 | `unlit run --detach` forks | The child closes every ticket descriptor it inherited, without unlocking. |
| 22 | The suite or the agent is started | It inherits no ticket (`O_CLOEXEC`). |
| 23 | An agent attempt fails and the step tries again | A new wait, a new place at the back. |
| 24 | An older build runs beside a newer one | Section 7. |
| 25 | `UNLIT_RESOURCES=off` | Nothing of the line is read or written. |

## 6. Failure modes and the worst case

In no row is the machine-wide limit raised, and in no row does a step fail: L2 and L3 hold by construction (D3,
4.4). "Idle" means a free slot nobody takes.

| Failure | What the line does | Worst case |
|---|---|---|
| A dead waiter | Its ticket's lock is free; the next ask that counts it removes the file. | Nothing. No ask is lost. |
| A frozen waiter (alive, never asks) | Its ticket stays alive. Each step behind yields `2 x places ahead` asks, at most 12. | About 10 s idle per grant for each frozen place ahead, at most about a minute, for as long as it is frozen. |
| A capped waiter at the front | The same, and only when free slots are not more than the places ahead. | The same. A run with a ceiling and four lanes can keep three capped places in line. |
| A waiter with a lower limit | The same. | The same. |
| A slow waiter (its ask takes more than 10 s) | The step behind it yields and takes the slot. | One step is overtaken once. |
| A full disk | `take` fails; the step holds a place without a ticket: it stands behind every ticket, others do not see it, its refusals are counted. | Steps that could get no ticket are served in the order of their polls, as today, and at most a minute behind stuck tickets. Existing tickets keep working. |
| An unwritable or unreadable line folder, a file in its place, no descriptors left | `standing` answers "nobody ahead". | That process ignores the line: today's behaviour for it, and it may overtake. |
| A mistake in the line's code (any exception) | Caught in `LineService`. | As the row above. Silent: see risk 3. |
| A busy `gate.lock` | `busy` as today; place and count unchanged. | A first ask stands in line 5 s later than it could. A process frozen while it holds `gate.lock` blocks every claim of the class until it is killed: **that is so today**, and the line makes the lock's hold time a little longer (one folder listing and one probe per ticket ahead). |
| A suspended machine | Nothing reads a time. | Nothing. |
| A changed clock | Nothing reads a time. | Nothing. The limits' own rules for a clock are not touched. |
| The governor folder deleted under live runs | A waiter keeps a lock on a file nobody sees. | It is overtaken until it yields its way in; a minute per grant. The slots have the same weakness today, with a worse effect. |
| A fork while a step waits | The child drops the descriptors. | Nothing. |

## 7. Older and newer builds; the switch

- **An older build beside a newer one.** It never looks into `governor/line/` (it lists only `slots/<class>/`). It
  takes no ticket and honours none. The limits hold: both builds count the same slot files. For order: an old
  waiter wins a freed slot about one time in two against the first in line, instead of one in N+1 today; it gains,
  the line behind loses.
- **At the switch.** Nothing must be done for safety. For order, a run started before the upgrade keeps the old
  rule until its process ends: let it finish, or `unlit pause` and `unlit resume` it. No data is migrated.
- **Back to an older build.** It ignores the folder. `governor/line/` can be deleted when no run is live.

## 8. Tests

Every test works in `tmp_path` or the sandbox of `tests/fakes/edges.py`. None sleeps, none reads a clock. Real
child processes are driven through pipes, as `tests/modules/resources/adapters/slot_children.py` does.

| Tier | File | Proves |
|---|---|---|
| unit | `tests/modules/resources/application/logic/test_slot_grant.py` | the table of 4.2; L2 over every small combination; L4 |
| unit | `tests/modules/resources/adapters/test_flock_slot_files.py` | `decide` runs while the gate lock is held (the fact 4.3 stands on) |
| unit | `tests/modules/resources/adapters/test_flock_slot_line.py` | numbers, dead and live tickets, a number used again, errors; with real processes: a killed waiter, a forked child, a started program |
| integration | `tests/modules/resources/application/services/test_line_service.py` | places, counts, a place without a ticket, an unreadable line, a mistake in the adapter |
| integration | `tests/modules/resources/application/test_claim_slot_line.py` | scenarios 2 to 6, 10 to 13, 15, 17 to 19 through the controller, several controllers on one sandbox |
| integration | `tests/modules/resources/application/test_claim_slot_adaptive.py` | scenarios 14, 16, and 17 in `adaptive` mode |
| integration | `tests/modules/resources/application/test_leave_line.py` | scenarios 7 and 20 |
| integration | `tests/modules/workflow/...` | one place per wait; left on a stop, on each error; the suite verdict in the same line |
| integration | `tests/modules/resources/application/test_claim_slot_processes.py` | three real processes in order; a killed and a stopped first in line |

The existing tests of `ClaimSlot`, `ReleaseSlot`, `ShowResources`, the slot files and the step's wait are not
edited: none names a place, so each must pass as it is. That is the regression proof for L8.

## 9. Risks

1. **The gate lock is held a little longer** at each claim of a step that waits. A folder listing and one probe per
   ticket ahead: microseconds. More `busy` answers are possible, each costs one poll.
2. **Order is not capacity.** A long suite still holds its slot. The measurement says the longest wait halves and
   some waits grow.
3. **A line that is ignored is silent.** No event says "the line could not be read". The sign is steps overtaking
   again. An event would be a new reason on `governor_limit`, whose `old` and `new` mean a limit; I did not bend it.
4. **Idle seconds.** A free slot waits up to one poll for the first in line (today: for anyone). Behind a stuck
   waiter, 10 s per grant.
5. **More `phase_upsert` events.** The text of a waiter changes from `limit` to `line` and back when a slot frees
   and another takes it: at most two more events per waiter per freed slot.
6. **Agent slots were not measured** (D8).
7. **The constants** (2 and 12) are first values.

## 10. Out of scope

- The place in `unlit status`, a count of waiters in `ShowResources` (D9).
- Fairness per run (D10). A way to switch the line off alone: `UNLIT_RESOURCES=off` switches the whole governor
  off, and a new switch would be a new option.
- Waking the first in line when a slot frees, a shorter poll.
- The limits, the "swapping" cut, the memory check, the in-process fallback.
- A process frozen while it holds `gate.lock`.
- The README line on a `TMPDIR` on disk (the proposal's "Also, after lb3").

## 11. The review of 2026-12-29, point by point

Each point was checked in the code first.

| Point | True? | Answer |
|---|---|---|
| H1 a reason of its own | Yes: `_take` names `project ceiling` for anything that is not `limit` or `memory`. | `line`, from the formula; the reason now comes from the verdict made inside `decide`. |
| H2 memory check with nothing running | Yes: `short and running >= 1`. | The clause `short` of `line` (4.2, scenario 14). |
| H3 project ceiling, inside a run | Yes. | `held + own_ahead >= ceiling` gives `line` (D5, scenario 12). |
| H3 between runs | Yes: `limit` is named before `project ceiling`. | The capped waiter keeps its place; the yield bounds the cost (scenario 11). |
| H4 a line error must not become `SlotLocksUnavailable` | Yes: `adaptive` would fall to `_in_process`, `fixed` raises to the step. | An error type of its own, caught in `LineService`; the slot files are a separate adapter (D11). |
| H5 limits differ by process | Yes: `MachineService` caches the facts and the config; the temp folder changes `auto`. | The yield (scenario 13). |
| H6 no safe clock for a renewal | Yes. | No renewal, no time (D1). |
| H7 old builds | Yes. | Not solvable in the new build; section 7. |
| The simpler rule | Sound. | Taken (D1), with the cap, the own count and the place without a ticket added. |
| M1 `busy` first ask | Yes. | Accepted: 5 s. The text half does not apply: the place is not shown. |
| M2 no path to end a wait | Yes. | `ClaimSlot.place`, `SlotWithheld.place`, `LeaveLine` (not a field of `ReleaseSlot`: a place is not a hold, and `release` also samples). |
| M3 an ask that names no waiter | Yes. | It takes no place **and is not held back by the line** (L8). Rejected as written ("takes no place" only): held back with no count, it could wait without end behind a frozen ticket. |
| M4 the place in the text | Yes. | Left out (D9). |
| M5 the suite verdict | Yes: it calls `holding`. | No code (L13); one test. |
| M6 per step | Yes. | D10. |
| Cards: the port changes in card 1 | Not with D11. | `SlotFiles` does not change at all. |
| Cards: fork with the descriptor | Agreed in substance. | The hook is card 4, with its test; the adapter is not wired into the program before card 5 and not used by a run before card 8. |
| Missing tests | Yes. | All in section 8. |

## 12. For the owner

1. `LINE_PATIENCE = 2` and `LINE_PATIENCE_MAX = 12`: 10 s per stuck place, a minute at most.
2. Both classes from the start, `agent` unmeasured (D8).
3. A capped waiter keeps its place (D5): fair inside a run, and up to 10 s idle per grant for other runs when a
   project sets a ceiling. No project of yours sets one today.
4. No signal when the line is ignored (risk 3), and no switch for the line alone.
5. At the switch: let old runs finish, or pause and resume them.
