"""The one wall-clock wait of the tests: poll a condition another thread makes true, failing after a timeout."""

import time
from collections.abc import Callable


def wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None:
    """Return as soon as `condition()` holds, at once when it already does; raise `AssertionError(message)` once `timeout`
    seconds pass without it holding.
    """
    if condition():
        return
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() >= deadline:
            raise AssertionError(message)
        time.sleep(0.001)
