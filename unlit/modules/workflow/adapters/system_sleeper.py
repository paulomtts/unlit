from collections.abc import Callable

from unlit.infra.sleeper import sleep as system_sleep
from unlit.modules.workflow.application.ports.sleeper import Sleeper


class SystemSleeper(Sleeper):
    """Pauses through the given callable, the thread-blocking sleep by default."""

    def __init__(self, sleep: Callable[[float], None] = system_sleep) -> None:
        self._sleep = sleep

    def sleep(self, seconds: float) -> None:
        """Call the given callable with `seconds`."""
        self._sleep(seconds)
