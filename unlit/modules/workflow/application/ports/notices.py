from collections.abc import Mapping
from typing import Protocol


class Notices(Protocol):
    """Where notices about a run (warnings, limits, costs) are recorded."""

    def record_notice(
        self,
        kind: str,
        payload: Mapping[str, object],
        *,
        story_id: str | None = None,
        card_id: str | None = None,
        phase: str | None = None,
        attempt: int | None = None,
    ) -> None:
        """Record a notice of `kind` with `payload` and the given coordinates on the run this process holds. Never raises
        when the store refuses the write (busy after its retries, or no run held); any other error propagates."""
        ...
