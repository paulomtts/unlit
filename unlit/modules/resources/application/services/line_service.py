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
        set. Its count becomes one more for `"line"` and 0 for any other reason. A place left during the call keeps no
        ticket and the answer is `None`. On any other error the place is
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
                kept = self._places.get(number) is held
                if kept:
                    if taken is not None:
                        held.ticket = taken
                    held.passes = held.passes + 1 if reason == "line" else 0
            if not kept:
                if taken is not None:
                    self._line.drop(kind, taken)
                return None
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
