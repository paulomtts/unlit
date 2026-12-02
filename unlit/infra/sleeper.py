import time


def sleep(seconds: float) -> None:
    """Block the calling thread for `seconds`, as `time.sleep` does."""
    time.sleep(seconds)
