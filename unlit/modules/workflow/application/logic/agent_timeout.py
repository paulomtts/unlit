"""How long an agent phase may run: never less than a floor strictly above the launcher's own timeout."""

from datetime import timedelta

from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

LAUNCHER_TIMEOUT: timedelta = timedelta(seconds=1800)
"""How long the launcher lets one agent process run."""

AGENT_TIMEOUT_FLOOR: timedelta = LAUNCHER_TIMEOUT + LAUNCHER_MARGIN
"""The lowest agent-phase timeout, strictly above `LAUNCHER_TIMEOUT`."""


def agent_timeout(minutes: int) -> timedelta:
    """`minutes` as a timeout, raised to `AGENT_TIMEOUT_FLOOR` when it is not above it."""
    return max(timedelta(minutes=minutes), AGENT_TIMEOUT_FLOOR)
