from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import ControlRecord


class FakeControlRequests:
    """`ControlRequests` that answers `record`, or raises `raises` when it is set; with neither, a call raises
    `AssertionError`. Each call's `(run_id, command, root, now)` is kept in `calls`, and the answers its `is_live` gives
    about each lease of `probe`, in order, as one tuple in `verdicts`."""

    def __init__(
        self, record: ControlRecord | None = None, *, raises: BaseException | None = None, probe: Sequence[LeaseRow] = ()
    ) -> None:
        self.record = record
        self.raises = raises
        self.probe = tuple(probe)
        self.calls: list[tuple[str, str, Path, datetime]] = []
        self.verdicts: list[tuple[bool, ...]] = []

    def request(
        self, run_id: str, command: str, root: Path, now: datetime, is_live: Callable[[LeaseRow], bool]
    ) -> ControlRecord:
        self.calls.append((run_id, command, root, now))
        self.verdicts.append(tuple(is_live(lease) for lease in self.probe))
        if self.raises is not None:
            raise self.raises
        if self.record is None:
            raise AssertionError("FakeControlRequests was asked without a scripted record")
        return self.record
