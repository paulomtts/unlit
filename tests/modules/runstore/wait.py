"""The one wall-clock wait of the tests: poll a condition another thread makes true, failing after a timeout."""

import time
from collections.abc import Callable


def wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None:
    """Return as soon as `condition()` holds; raise `AssertionError(message)` once `timeout` seconds pass first.

    The condition is checked before the clock is read, so one already true returns at once, and the timeout only
    expires on failure.
    """
    if condition():
        return
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() >= deadline:
            raise AssertionError(message)
        time.sleep(0.001)
