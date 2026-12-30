# The slot line: design

Date: 2026-12-29. Status: design, reviewed twice, not built. Built after run lb3 has landed on `dev`.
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
Every error in it ends in today's behaviour (no order), never in a failed step. The price is about 350 lines of
code and about 1,250 lines of tests, in 12 cards and one card of documentation.

## 2. Requirements

| Id | Requirement |
|---|---|
| L1 | Order. While a step waits in line, no step refused after it starts before it, unless L4 applies. |
| L2 | Never above the limit. A claim is granted only when today's three checks (limit, memory, project ceiling) grant it. The line only adds refusals. |
| L3 | Never a failed step. No error of the line, and no mistake in its code, reaches the step. The claim is then decided as if there were no line. |
| L4 | Bounded in asks. A step is refused for the line at most `min(2 x places ahead, 12)` asks in a row without the line moving (a place ahead of it leaving). The next ask ignores the line. This bounds asks, not time: asks are 5 s apart unless an ask itself is slow. |
| L5 | A dead waiter costs nothing: its place is not counted from the next ask on. |
| L6 | No clock. Order comes from a counter, the bound from a count of asks. Nothing in the line reads a time. |
| L7 | One place per wait, given up on every way the wait can end: a grant, a stop, an error, the death of the process. |
| L8 | A claim that names no place is decided exactly as today and touches no file of the line. |
| L9 | Both classes, `agent` and `gate`, each with its own line. |
| L10 | When the slot locks cannot be taken, the governor decides inside the process as today and ignores the line. With `UNLIT_RESOURCES=off` nothing of the line is read or written. |
| L11 | Nothing stored in `runs.db` changes shape. No new command, option, event kind or exit code. New and visible: the reason `line` and the suffix `; line fault: <error>` in the existing waiting text, and the folder `<data dir>/governor/line/`. |
| L12 | A forked child holds no place of its parent; a started program inherits none. |
| L13 | The verification of a merged base and of the integrated branch waits in the same line. |
| L14 | A line that cannot be used is not silent: a step that waits shows the error in its waiting text; after a defect that gave the step's place up, once. |

## 3. Decisions

The owner decided the goal. Every decision below is technical and was made by the maintaining session, D2 after the
second review.

**D1. The basis is the first review's rule: numbered `flock` tickets and a bounded yield counted in asks.** The
draft's 20-second renewal and its "not counted" mark are dropped. The rule is sound: it needs no clock (L6), it
covers the frozen, the capped and the lower-limit waiter with one mechanism, and its worst case is counted in asks.
Rejected: renewal by time (no safe clock: a clock set back, a suspend, a slow waiter); a mark "not counted" on a
ticket (state another process must trust).

**D2. One grant formula, a pure function, section 4.2: anyone ahead means `line`, until the patience runs out.**
The reasons are checked in this order: `limit`, `memory`, `project ceiling`, `line`. The first three are today's,
word for word. `line` comes last, so a step is told `line` only when it could start if nobody were ahead.
The first design let a step pass when more slots were free than places ahead, and needed two more clauses (short
memory; the run's own places under its ceiling). The plain rule covers both by itself: with memory short only the
first in line can start, and inside a run the earlier step is always ahead.
Price: when several slots are free, the k-th in line starts up to about `k x 5 s` after the first instead of at
once; and a step behind a stuck place yields even when slots are free (risk 3).
Rejected: `line` first (it would hide the real cause, and the yield would count asks made while the slots were full).

**D3. The line never grants.** The formula returns "start" only when the three checks pass. The yield lifts the
`line` veto alone. This is the whole safety argument for L2, and one test checks it over every combination of small
inputs.

**D4. The yield: 2 asks per place ahead, at most 12; the count starts again when the line moves.** A healthy waiter
ahead takes a free slot at its next ask, within one poll. Two asks give it twice that. The factor per place keeps
the order among the steps behind a stuck one. The cap gives one plain bound (L4). The count of a place is set to 0
when the number ahead of it falls: a step that waited behind a slow first in line must not jump the second the
moment the first leaves. Both numbers are constants (`LINE_PATIENCE = 2`, `LINE_PATIENCE_MAX = 12`).

It still ends. For a place with a ticket, the number ahead never rises (4.1), so it falls at most `ahead` times.
Between two falls at most `min(2 x ahead, 12)` answers of `line` follow each other. So while the three checks pass,
a step with `a` places ahead is refused for the line at most `sum over k = 1..a of min(2k, 12)` times, and each fall
is a step ahead of it that left the line.

**D5. A capped waiter keeps its place.** One rule for the life of a place (D6), no special case. A step of another
run behind a waiter that is at its own project ceiling yields 2 asks per such place. Inside one run the order holds
by D2.
Rejected: a capped claim holds no place. It costs nothing to others, but inside a run the order is then the order of
the polls again.

**D6. The life of a place.** Taken at the first ask that is refused for any reason but `busy`. Kept, with the same
number, at every later ask. Given up: by the governor right after a grant (a slot grant and an in-process grant
alike); by the wait when it ends any other way (`LeaveLine`); by the kernel when the process dies. Section 5 lists
every way. Giving up is closing a descriptor: it needs no lock. The file is removed later, by the next ask that
counts it, under the gate lock.

**D7. An ask names its place by a number this process gave it, as it names a hold.** `ClaimSlot.place`: `None` (no
place, decided as today), `NEW_PLACE` (0: "give me a place when you refuse me") or the place a `SlotWithheld`
answered. A place is a counter of the process, never used twice, so a place left twice or named after it was left
can harm no other. A place can exist without a ticket (a full disk): it then stands behind every ticket, later ones
too, and its refusals are still counted.
Rejected: the ticket's number as the name (a number is used again once its file is gone, so a second `leave` could
drop another step's ticket); the thread as the name; a random id (a new edge port).

**D8. Both classes from the start.** The code path is the same. Waits for `agent` slots were not measured: this is a
decision on symmetry and on the goal's words ("one of its kind"), not on evidence.

**D9. `unlit status` does not show the place.** It would cost a field through two modules, one `phase_upsert` event
per waiter per move of the line, and exact texts in five test files. A reader that counts the line would have to
probe tickets outside the gate lock, which the design forbids (4.3).

**D10. Fairness is per step, not per run.** Each waiting step has its own place. Each attempt of an agent step is a
new wait and a new place; so is a step that was paused and resumed.

**D11. The line is a second adapter, and the slot files are not touched.** `FlockSlotFiles` and its port do not
change by one line. The line's files are handled by a new adapter in its own folder, called only from inside the
`decide` callback, where `SlotFiles.claim` already holds the class's gate lock. A line error has its own error type
and is caught in one service; it can never be read as `SlotLocksUnavailable`.

**D12. A fault of the line shows in the waiting text.** `LineService` keeps the text of the last failure of each
class's line. The governor appends it to the reason of a withheld claim that names a place:
`waiting for a gate slot: 1 running, limit 1 (limit; line fault: [Errno 28] No space left on device: '...')`. The
plain reason is what the count sees. No event kind is added; the text is the existing phase detail.

**D13. At the switch** old runs are left to end, or paused and resumed (section 7).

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
descriptor holds its lock, **dead** otherwise. The number is one above the highest of: the files in the folder, and
the tickets of the class this process holds. So a new ticket is above every ticket alive in the folder at that
moment, and the number ahead of a ticket never rises while its file is there. Numbers are used again once the folder
is empty; only the order among live tickets matters.

**The one rule of the folder: a ticket is created, probed and removed only while the class's gate lock is held.**
So no two processes pick the same number, no prober meets a ticket between its creation and its lock, and no file
is removed while another process may be opening it. Closing one's own ticket needs no lock.

### 4.2 The grant formula

`unlit/modules/resources/application/logic/slot_grant.py`:

```python
LINE_PATIENCE = 2
LINE_PATIENCE_MAX = 12

def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0,
) -> str | None:
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        return "line"
    return None
```

- `running`, `limit`, `short`, `held`, `ceiling`: as today (slots of the class held machine-wide; this process's
  limit; free memory below the reserve plus the class's cost; slots this process holds; the project's ceiling).
- `ahead`: live places ahead of the asker. `passes`: how many asks in a row this place was answered `line` since
  the number ahead of it last fell.
- `None` means "start". With `ahead == 0` the function is today's expression, bit for bit.

| running | limit | short | held | ceiling | ahead | passes | verdict | why |
|---|---|---|---|---|---|---|---|---|
| 0 | 2 | no | 0 | none | 0 | 0 | start | as today |
| 2 | 2 | no | 0 | none | 0 | 0 | `limit` | as today |
| 3 | 1 | no | 0 | none | 2 | 9 | `limit` | a cut below the running; no yield against the limit |
| 1 | 2 | yes | 0 | none | 0 | 0 | `memory` | as today |
| 0 | 2 | yes | 0 | none | 0 | 0 | start | the floor, as today |
| 0 | 4 | no | 1 | 1 | 0 | 0 | `project ceiling` | as today |
| 2 | 2 | no | 1 | 1 | 0 | 0 | `limit` | `limit` before `project ceiling`, as today |
| 1 | 2 | yes | 1 | 1 | 0 | 0 | `memory` | `memory` before `project ceiling`, as today |
| 1 | 2 | no | 0 | none | 1 | 0 | `line` | one step ahead |
| 0 | 4 | no | 0 | none | 1 | 0 | `line` | one step ahead, even with three slots free |
| 0 | 2 | yes | 0 | none | 1 | 0 | `line` | short memory, none running: the first in line starts, not this one |
| 1 | 2 | no | 0 | none | 1 | 1 | `line` | one yield is not enough |
| 1 | 2 | no | 0 | none | 1 | 2 | start | refused twice in a row: the one ahead does not take it |
| 1 | 2 | no | 0 | none | 2 | 3 | `line` | two ahead need four |
| 1 | 2 | no | 0 | none | 9 | 12 | start | the cap |
| 1 | 2 | yes | 0 | none | 1 | 2 | `memory` | the yield lifts `line` only |

### 4.3 The tickets: a port and an adapter

`unlit/modules/resources/application/ports/slot_line.py`:

```python
class SlotLine(Protocol):
    def take(self, kind: SlotKind) -> int: ...
    def ahead(self, kind: SlotKind, ticket: int | None) -> int: ...
    def drop(self, kind: SlotKind, ticket: int) -> bool: ...
```

- `take`: make the class's folder when missing, create and lock the ticket whose number is one above the highest
  file of the folder and the highest ticket of the class this instance holds, answer the number. Raises
  `SlotLineUnavailable(text)` for any `OSError`, with nothing held.
- `ahead`: how many tickets of the class with a number below `ticket` (every ticket for `None`) are alive. A ticket
  of this instance is alive without a probe. Any other is opened read-only and probed with a `flock` without
  waiting: not obtained means alive; obtained means **dead and not counted, whether or not its file can then be
  removed** (a failing `unlink` is ignored). Tickets at or above `ticket` are not opened. 0 for a missing folder;
  creates nothing. Raises `SlotLineUnavailable` when the folder cannot be listed or a ticket cannot be opened or
  probed.
- `drop`: close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
  does not hold. Never raises. The file stays until a later `ahead` removes it.
- `take` and `ahead` are called only under the class's gate lock; `drop` at any time.

`unlit/modules/resources/adapters/flock_slot_line.py`: `FlockSlotLine(folder: Path, flocks: FlockFiles)`. It takes
no lock, opens nothing and makes no folder when built. It registers the same at-fork hook as `FlockSlotFiles`: in a
forked child every ticket descriptor is closed without unlocking and forgotten (L12).

`unlit/modules/resources/domain/errors.py`: `SlotLineUnavailable(text)`, shaped as `SlotLocksUnavailable`.

There is no reader outside the gate lock: `unlit status`, the sampler and `ShowResources` never look into the folder.

### 4.4 The places: `LineService`

`unlit/modules/resources/application/services/line_service.py`. It keeps, per place of this process: the class, the
ticket (or none), the count of `line` answers, and the number ahead at its last count. It keeps, per class, the
text of the line's last failure.

**No method raises. The whole body of each method is inside one `try`, and `except Exception` answers the value
named below** (L3). This is on purpose: a mistake anywhere in the line's code must end as "no line", not as a failed
step.

```python
class LineService:
    def __init__(self, line: SlotLine) -> None: ...
    def standing(self, kind: SlotKind, place: int | None) -> tuple[int, int]: ...
    def refused(self, kind: SlotKind, place: int | None, reason: str) -> int | None: ...
    def leave(self, place: int | None) -> bool: ...
    def fault(self, kind: SlotKind) -> str | None: ...
```

- `standing`: `(ahead, passes)`. `(0, 0)` for `place=None`, touching no file. For a place this service holds:
  `line.ahead(kind, its ticket)`; when that is lower than at the place's last count, its count becomes 0; the
  number is remembered. For `NEW_PLACE`, a place it does not hold, or a place without a ticket: `line.ahead(kind,
  None)`, with the place's count, 0 for a new one. A count that works clears the class's fault. On any error:
  `(0, 0)`, and the class's fault is the error's text.
- `refused`: `None` for `place=None`. Otherwise the place to name at the next ask: the same place, or a new one for
  `NEW_PLACE` or a place it does not hold. A place without a ticket tries `line.take(kind)` once per call; a
  `SlotLineUnavailable` leaves it without one and sets the class's fault. The count becomes `count + 1` for the
  reason `line` and 0 for any other. On any other error: the place this call worked on, new or named, is given up
  (forgotten, its ticket dropped, each ignoring a further error), the class's fault is `<type>: <text>`, and the
  answer is `None`, so the wait goes on without a place and is decided as today.
- `leave`: forget the place and drop its ticket: `True`; `False`, changing nothing, for `None`, `NEW_PLACE`, a place
  it does not hold, or on any error.
- `fault`: the text of the class's last failure, `None` when its last count worked; `None` on any error.
- `standing` and `refused` are called under the gate lock; `leave` and `fault` at any time.
- The service's own `threading.Lock` guards its dictionaries and counter only. No call of the port, and no call of
  another method of the class, is made while it is held. "No method raises" does not cover a method that hangs: a hang
  under the gate lock would stop every run on the machine.

### 4.5 The governor

`GovernorService.__init__(machine, slots, sampler, clock, governed, line: LineService)`. Only `_take` and
`_in_process` change.

```python
def _take(self, cmd, limit, short, changes):
    seen: list[tuple[str, int | None]] = []

    def decide(running: int) -> bool:
        ahead, passes = self._line.standing(cmd.kind, cmd.place)
        reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                              ceiling=cmd.ceiling, ahead=ahead, passes=passes)
        if reason is not None:
            seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
        return reason is None

    try:
        hold, running = self._slots.claim(cmd.kind, limit, decide)
    except BaseException:
        for _, place in seen:
            if place != cmd.place:
                self._line.leave(place)
        raise
    if hold is not None:
        self._line.leave(cmd.place)
        return SlotGranted(hold, changes)
    if running is None:
        return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
    reason, place = seen[0]
    fault = None if cmd.place is None else self._line.fault(cmd.kind)
    return SlotWithheld(limit, running, reason if fault is None else f"{reason}; line fault: {fault}", changes, place)
```

- The place is given up after the slot is held, not before.
- The `except` closes one leak: a claim that fails after `refused` gave a first ask its place would leave a ticket
  nobody names.
- `busy`: nothing was decided, so the place and its count are as they were; a first ask keeps `NEW_PLACE`.
- `_in_process` (the slot locks cannot be taken): decided as today, the line not asked (L10). A grant leaves the
  place; a refusal answers `cmd.place` unchanged, with no suffix.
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
not change. `SlotWithheld.reason` gains the value `line` and the suffix `; line fault: <error>`. `SlotWithheld.place`
is the place to name at the next ask: a place, `NEW_PLACE` (a `busy` first ask), or `None` (the claim named none, or
the line gave the place up after a defect).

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

`SuiteVerdictService.judge` already waits through `holding`, so L13 needs no code. The waiting text's format is
unchanged; its reason can now read `line`, or carry the fault suffix.

### 4.8 Wiring

`unlit/bootstrap/ports.py`: `ResourcesPorts.line: SlotLine`. `unlit/bootstrap/app.py`, function `_resources`:
`line=FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())`, one `LineService(ports.line)` handed to
the governor and to the controller.

The line is live in a run only from the card that makes `SlotWaitService` name a place (plan card 11). Until then
every claim names none and is decided as today (L8). Reverting that one card switches the line off.

## 5. Every scenario

Polls are 5 s apart. "A, B, C" are waiting steps in the order of their places.

| # | Scenario | What happens |
|---|---|---|
| 1 | A slot is free, nobody waits | Granted at the first ask. No ticket, no folder made. |
| 2 | Slots full, a step asks | `limit`; it takes a place. Same place at every later ask. |
| 3 | One slot frees; C asks before A | C: `line`. B: `line`. A: granted at its next ask. Then B and C read `limit` again. |
| 4 | Two slots free at once | A: granted at its next ask. B: `line` until A is granted, then granted at its next ask: up to about 5 s after A. C: `line`, then `limit`. |
| 5 | A step arrives while a slot is free and others wait | `line`; it takes a place behind them. |
| 6 | A is granted | Its place is given up after the slot is held. B is first. |
| 7 | A is paused or canceled while it waits | The wait leaves the place. B is first at its next ask. |
| 8 | A's wait ends by an error (journal busy, lease lost, a refused claim, an interrupt) | Same as 7: the `finally` leaves the place. |
| 9 | A's process is killed | The kernel frees the ticket; the next ask that counts it does not count it and removes the file. |
| 10 | A's process is frozen (`SIGSTOP`, hung) | B is refused `line` twice, then granted. C needs four, counted again from 0 once B has left. A keeps its place for when it wakes. |
| 11 | A is at its project ceiling, B is another run's | As 10, also when several slots are free. |
| 12 | A and B are steps of one run with a ceiling of 1; the run's slot frees; B asks first | B: `line`. A: granted. B: `project ceiling`. |
| 13 | A's process has a lower limit than B's | A reads `limit`, B reads `line` twice, then is granted. |
| 14 | Memory is short, nothing runs | B: `line`. A is granted (the floor). B: `memory`. |
| 15 | The gate lock is held by another claim | `busy` as today. The place and its count are unchanged. A first ask gets no place until its next ask. |
| 16 | The slot locks cannot be taken (`adaptive`) | In-process as today; the line is ignored. A grant leaves a place held from before. |
| 17 | The line's folder cannot be listed, or a ticket cannot be opened | The claim is decided as without a line. A withheld step shows `; line fault: <error>`. No step fails. |
| 18 | A ticket cannot be made (a full disk) | The step holds a place without a ticket and shows the fault. It tries again at every ask. |
| 19 | The line's code raises something unexpected | The claim is decided as without a line; a place being worked on is given up; the fault is shown. |
| 20 | A claim names no place (a test, any caller that does not wait) | As today. No file of the line is touched. |
| 21 | A claim names a place this process does not hold | It is a new place, at the back. |
| 22 | `leave` twice, or for a place never given | Nothing happens. |
| 23 | `unlit run --detach` forks | The child closes every ticket descriptor it inherited, without unlocking. |
| 24 | The suite or the agent is started | It inherits no ticket (`O_CLOEXEC`). |
| 25 | An agent attempt fails and the step tries again | A new wait, a new place at the back. |
| 26 | An older build runs beside a newer one | Section 7. |
| 27 | `UNLIT_RESOURCES=off` | Nothing of the line is read or written. |

## 6. Failure modes and the worst case

In no row is the machine-wide limit raised, and in no row does a step fail: L2 and L3 hold by construction (D3,
4.4). "Idle" means a free slot nobody takes. Times assume asks 5 s apart.

| Failure | What the line does | Worst case |
|---|---|---|
| A dead waiter | Its ticket's lock is free; the next ask that probes it does not count it. | Nothing. No ask is lost. |
| A frozen waiter (alive, never asks) | Its ticket stays alive. Each step behind yields `2 x places ahead` asks, at most 12, before every start. | About 10 s idle per start for each frozen place ahead, at most about a minute per start, for as long as it is frozen. With old-build waiters present too: section 7. |
| A capped waiter at the front | The same, also when slots are free. | The same. A run with a ceiling and four lanes can keep three capped places in line (risk 3). |
| A waiter with a lower limit | The same. | The same. |
| A slow waiter (its ask takes more than two polls) | The step behind it yields and takes the slot. | One step is overtaken once. |
| A full disk | `take` fails; the step holds a place without a ticket. It stands behind every ticket, later ones too; others do not see it. Counting and removing still work. The fault shows. | Steps without a ticket start only when no ticket is ahead or the ones ahead do not move for their patience; among themselves they are served in the order of their polls, as today. Existing tickets keep their order. No bound in time while ticket holders keep arriving and leaving. |
| A dead ticket that cannot be removed | Not counted; tried again at each count. | A wasted `unlink` per count. |
| An unreadable line folder, a file in its place, a ticket that cannot be opened, no descriptors left | `standing` answers "nobody ahead"; the fault shows. | That process ignores the line: today's behaviour for it, and it may overtake. |
| A mistake in the line's code (any exception) | Caught in `LineService`; the fault shows. | As the row above. |
| A busy `gate.lock` | `busy` as today; place and count unchanged. | A first ask stands in line one poll later than it could. A process frozen while it holds `gate.lock` blocks every claim of the class until it is killed: **that is so today**; the line makes the lock's hold time a little longer (one folder listing and one probe per ticket ahead). |
| A suspended machine | Nothing reads a time. | Nothing. |
| A changed clock | Nothing reads a time. | Nothing. The limits' own rules for a clock are not touched. |
| The line folder deleted under live runs | A waiter keeps a lock on a file nobody sees. Its own later tickets still number above it; other processes start again at 1. | It is overtaken by other processes until it yields its way in. Order among the tickets made after the deletion holds. |
| A fork while a step waits | The child drops the descriptors. | Nothing. |

## 7. Older and newer builds; the switch

- **An older build beside a newer one.** It never looks into `governor/line/` (it lists only `slots/<class>/`). It
  takes no ticket and honours none. The limits hold: both builds count the same slot files.
- **Order while both run.** An old waiter wins a freed slot about one time in two against the first in line,
  instead of one in N+1 today: it gains, the line behind loses.
- **The bad case: old waiters and a stuck first in line together.** A frozen (or capped) place is first, a new
  waiter N is behind it, an old waiter O polls. A slot frees. N must be refused twice (10 s); O takes the slot at
  its next poll (within 5 s). N reads `limit` again and its count starts again. This repeats at every freed slot for
  as long as old waiters are there: N can wait until the old runs have finished. The limit is never passed. The way
  out is in the person's hands: end the stuck run, or pause and resume the old ones.
- **At the switch (D13).** Nothing must be done for safety. For order, a run started before the upgrade keeps the
  old rule until its process ends: let it finish, or `unlit pause` and `unlit resume` it. No data is migrated.
- **Back to an older build.** It ignores the folder. `governor/line/` can be deleted when no run is live.

## 8. Tests

Every test works in `tmp_path` or the sandbox of `tests/fakes/edges.py`. None sleeps, none reads a clock. Real
child processes are driven through pipes, as `tests/modules/resources/adapters/slot_children.py` does.

| Tier | File | Proves |
|---|---|---|
| unit | `tests/modules/resources/application/logic/test_slot_grant.py` | the table of 4.2; L2 over every small combination; L4 |
| unit | `tests/modules/resources/adapters/test_flock_slot_files.py` | `decide` runs while the gate lock is held (the fact 4.3 stands on) |
| unit | `tests/modules/resources/adapters/test_flock_slot_line.py` | numbers, dead and live tickets, a dead ticket that cannot be removed, a number used again, errors; with real processes: a killed waiter, a forked child, a started program |
| integration | `tests/modules/resources/application/services/test_line_service.py`, `test_line_service_faults.py` | places, counts, the count starting again; a place without a ticket, an unreadable line, a mistake in `ahead` and in `take`, the fault text |
| integration | `tests/modules/resources/application/test_claim_slot_line.py` | scenarios 2 to 6, 10 to 13, 15, 17, 20, 21 through the controller, several controllers on one sandbox |
| integration | `tests/modules/resources/application/test_claim_slot_adaptive.py` | scenarios 14, 16, and 17 in `adaptive` mode |
| integration | `tests/modules/resources/application/test_leave_line.py` | scenarios 7 and 22 |
| integration | `tests/modules/workflow/...` | one place per wait; left on a stop, on each error; the fault in the text; the suite verdict in the same line |
| integration | `tests/modules/resources/application/test_claim_slot_processes.py` | three real processes in order; a killed and a stopped first in line |

The existing tests of `ClaimSlot`, `ReleaseSlot`, `ShowResources`, the slot files and the step's wait are not
edited. At the level of `resources` none names a place, so each must pass as it is (L8). At the level of `workflow`
each has one waiter and a working line, so its texts and its counts of sleeps must stay.

## 9. Risks

1. **The gate lock is held a little longer** at each claim of a step that waits. A folder listing and one probe per
   ticket ahead. More `busy` answers are possible, each costs one poll.
2. **Order is not capacity.** A long suite still holds its slot. The measurement says the longest wait halves and
   some waits grow.
3. **A project ceiling slows other projects' starts, even on an idle machine.** Sequence: run X has `agents_max = 2`
   and four lanes; two of its steps wait at X's ceiling and hold places 1 and 2. A step of run Y asks while agent
   slots are free. Today it starts at once. With D2 it reads `line` four times (20 s), then starts; so does every
   later step of Y while X's two wait. At most 12 asks per start. No project sets a ceiling today (checked: this
   repository's `unlit.toml` and each `unlit.toml` directly under `~/Code`). If ceilings come into use, the first remedy is D5's rejected
   alternative (a capped claim holds no place).
4. **Idle seconds.** A free slot waits up to one poll for the first in line (today: for anyone). With several slots
   free, one poll more per place (D2). Behind a stuck place, two polls per place.
5. **More `phase_upsert` events.** The text of a waiter changes from `limit` to `line` and back when a slot frees
   and another takes it: at most two more events per waiter per freed slot. A fault adds one per change of its text.
6. **Agent slots were not measured** (D8).
7. **Old builds and a stuck first in line together** can hold new waiters until the old runs end (section 7).

## 10. Out of scope

- The place in `unlit status`, a count of waiters in `ShowResources` (D9).
- Fairness per run (D10). A way to switch the line off alone: `UNLIT_RESOURCES=off` switches the whole governor
  off, and a new switch would be a new option.
- Waking the first in line when a slot frees, a shorter poll.
- The limits, the "swapping" cut, the memory check, the in-process fallback.
- A process frozen while it holds `gate.lock`.
- The README line on a `TMPDIR` on disk (the proposal's "Also, after lb3").

## 11. The reviews, point by point

**First review (of the draft).** Each point was checked in the code.

| Point | True? | Answer |
|---|---|---|
| H1 a reason of its own | Yes: `_take` names `project ceiling` for anything that is not `limit` or `memory`. | `line`, from the formula; the reason comes from the verdict made inside `decide`. |
| H2 memory check with nothing running | Yes: `short and running >= 1`. | D2: anyone ahead means `line` (scenario 14). |
| H3 project ceiling, inside a run | Yes. | D2 (scenario 12). |
| H3 between runs | Yes: `limit` is named before `project ceiling`. | The capped waiter keeps its place; the yield bounds the cost (scenario 11, risk 3). |
| H4 a line error must not become `SlotLocksUnavailable` | Yes: `adaptive` would fall to `_in_process`, `fixed` raises to the step. | An error type of its own, caught in `LineService`; a separate adapter (D11). |
| H5 limits differ by process | Yes: `MachineService` caches the facts and the config. | The yield (scenario 13). |
| H6 no safe clock for a renewal | Yes. | No renewal, no time (D1). |
| H7 old builds | Yes. | Not solvable in the new build; section 7. |
| M1 `busy` first ask | Yes. | Accepted: one poll. |
| M2 no path to end a wait | Yes. | `ClaimSlot.place`, `SlotWithheld.place`, `LeaveLine` (not a field of `ReleaseSlot`: a place is not a hold, and `release` also samples). |
| M3 an ask that names no waiter | Yes. | It takes no place **and is not held back by the line** (L8). "Takes no place" alone is rejected: held back with no count, it could wait without end behind a frozen ticket. |
| M4 the place in the text | Yes. | Left out (D9). |
| M5 the suite verdict | Yes: it calls `holding`. | No code (L13); one test. |
| M6 per step | Yes. | D10. |
| Cards: the port changes in card 1 | Not with D11. | `SlotFiles` does not change at all. |
| Cards: fork with the descriptor | Agreed in substance. | The hook is plan card 4, with its test; the adapter is not wired before card 5 and not used by a run before card 11. |

**Second review (of commit `983b914e`).**

| Point | Answer |
|---|---|
| Simpler formula | Taken (D2). One case is worse than in the first design and is written down as risk 3; it is inside the price the review named. |
| 1 no defect reaches a step | 4.4: the whole body of every method; `refused` gives the place up and answers `None`; 4.5: the `except` in `_take`. |
| 2 a dead ticket that cannot be removed | 4.3: dead and not counted. |
| 3 the low-memory test | Plan card 9: the limit is 2 before memory falls, and the answers say so. |
| 4 not silent | D12, L14. The suffix reads `line fault`, not `line ignored`: a place without a ticket is not ignored, it is at the back. |
| 5 the count starts again | D4, with the proof that it ends. |
| 6 statements too strong | L4, D7, section 6 (full disk), section 7. |
| 7 numbering above own tickets | 4.1, 4.3. |
| 8 card sizes | The plan: 12 cards, none above 200, a split named for each at 190 or above. |

## 12. Who decided what

- **The owner:** the goal of section 1. Nothing else in this document waits for the owner.
- **The maintaining session:** everything in section 3, among it the constants 2 and 12 (D4), both classes from the
  start (D8), a capped waiter keeps its place (D5), and what to do at the switch (D13).
