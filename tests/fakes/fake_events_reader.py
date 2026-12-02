from pathlib import Path

from unlit.modules.runstore.domain.events_read import EventsRead


class FakeEventsReader:
    """`EventsReader` answering `read` from either method, or raising `raises` when given. Every call is kept in
    `calls`, as `("run", run_id, after_seq, limit, tail, before_seq)` or `("escalations", project, after_seq, limit)`."""

    def __init__(self, read: EventsRead = EventsRead(0, ()), *, raises: BaseException | None = None) -> None:
        self.answer = read
        self.raises = raises
        self.calls: list[tuple[object, ...]] = []

    def read_run(
        self, run_id: str, after_seq: int | None, limit: int | None, tail: int | None, before_seq: int | None
    ) -> EventsRead:
        self.calls.append(("run", run_id, after_seq, limit, tail, before_seq))
        return self._answer()

    def read_escalations(self, project: Path | None, after_seq: int | None, limit: int | None) -> EventsRead:
        self.calls.append(("escalations", project, after_seq, limit))
        return self._answer()

    def _answer(self) -> EventsRead:
        if self.raises is not None:
            raise self.raises
        return self.answer
