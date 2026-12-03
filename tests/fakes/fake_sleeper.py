from tests.fakes.fake_clock import FakeClock


class FakeSleeper:
    """Records every pause in `sleeps`, never blocks, and moves `clock` forward by it when one is given."""

    def __init__(self, clock: FakeClock | None = None) -> None:
        self.clock = clock
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        if self.clock is not None:
            self.clock.advance(seconds)
