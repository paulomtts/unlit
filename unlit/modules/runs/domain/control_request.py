from dataclasses import dataclass
from datetime import datetime

from unlit.kernel.stop import Command


@dataclass(frozen=True)
class ControlRequest:
    """What asking a run to pause or cancel came to: `command` the one asked for, `effective` the strongest command now
    requested for the run's current lease (`cancel` over `pause`), `requested_at` when the reported request was made
    (the earlier covering one's time when `already_requested`), and `already_requested` whether an earlier request
    already covered this one, so that nothing new was recorded."""

    command: Command
    effective: Command
    requested_at: datetime
    already_requested: bool
