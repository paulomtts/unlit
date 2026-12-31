"""A step's wait for a governor slot of its class: the step runs only while it holds the slot."""
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL, SLOT_POLL, slot_waiting_detail
from unlit.modules.workflow.application.ports.notices import Notices
from unlit.modules.workflow.application.ports.sleeper import Sleeper
from unlit.modules.workflow.application.ports.step_slots import StepSlots
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.domain.errors import SlotWaitInterrupted
from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat


class SlotWaitService:
    """Holds a governor slot around a step's work, waiting for it while it is withheld; starts no thread. Also answers
    the machine's niceness for verification commands, from its slots."""

    def __init__(self, slots: StepSlots, notices: Notices, sleeper: Sleeper) -> None:
        self._slots = slots
        self._notices = notices
        self._sleeper = sleeper

    def gate_nice(self) -> int | None:
        """The slots' `gate_nice()` when it is above 0, else `None`: a niceness of 0 or less lowers nothing."""
        nice = self._slots.gate_nice()
        return nice if nice is not None and nice > 0 else None

    @contextmanager
    def holding(
        self,
        kind: str,
        seat: Seat,
        *,
        ceiling: int | None,
        stop: StopCheck | None,
        waiting: Callable[[str | None], None],
    ) -> Iterator[None]:
        """Run the block only while a slot of class `kind` is held, at most `ceiling` of them in this process.

        Each claim's limit changes are recorded, in order, as `governor_limit` notices at `seat`, granted or withheld.
        While the slot is withheld, `waiting` is given `slot_waiting_detail(kind, answer)` whenever that text differs
        from the last one it was given; then, when `stop` is given and asked, `waiting` is given
        `SLOT_INTERRUPTED_DETAIL` and `SlotWaitInterrupted(seat.phase)` is raised, nothing slept and nothing held;
        otherwise the wait sleeps `SLOT_POLL` seconds and claims again. `stop=None` is never asked. A withheld wait
        keeps one place in the line of class `kind` from its first refusal, naming the same place at every later ask,
        and gives it up when the wait ends, by a grant, a stop or any error. When a claim is granted after a wait,
        `waiting` is given `None` once before the block runs. The slot is given back once when the block ends, by any
        exception too, which propagates unchanged; a hold of `0` is never given back. An exception raised between the
        grant and the block (a notice record of the granted claim, or `waiting(None)`) gives the slot back once and
        propagates unchanged, the block not run. An error of the claim (`SlotsRefused`, or `ValueError` for a class
        other than `agent` and `gate`) propagates, nothing held.
        """
        hold = self._claim(kind, seat, ceiling, stop, waiting)
        try:
            yield
        finally:
            self._give_back(hold)

    def _claim(
        self, kind: str, seat: Seat, ceiling: int | None, stop: StopCheck | None, waiting: Callable[[str | None], None]
    ) -> int:
        shown: str | None = None
        waited = False
        place: int | None = NEW_PLACE
        try:
            while True:
                answer = self._slots.claim(kind, ceiling, place)
                place = answer.place
                try:
                    for change in answer.changes:
                        self._notices.record_notice(
                            "governor_limit", change, story_id=seat.story_id, card_id=seat.card_id, phase=seat.phase,
                            attempt=seat.attempt,
                        )
                    if answer.hold is not None and waited:
                        waiting(None)
                except BaseException:
                    self._give_back(answer.hold)
                    raise
                if answer.hold is not None:
                    return answer.hold
                waited = True
                detail = slot_waiting_detail(kind, answer)
                if detail != shown:
                    waiting(detail)
                    shown = detail
                if stop is not None and stop.stop_requested():
                    waiting(SLOT_INTERRUPTED_DETAIL)
                    raise SlotWaitInterrupted(seat.phase)
                self._sleeper.sleep(SLOT_POLL)
        finally:
            if place:
                self._slots.leave(place)

    def _give_back(self, hold: int | None) -> None:
        if hold is not None and hold != 0:
            self._slots.release(hold)
