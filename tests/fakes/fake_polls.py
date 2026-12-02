from collections.abc import Callable


class FakePolls:
    """`Polls`: wait `i` (from 0) runs `actions[i]` and returns `True`; once they are used up every wait returns `False`.
    `waits` counts every call, those that returned `False` included. An action may change the other fakes or raise."""

    def __init__(self, *actions: Callable[[], None]) -> None:
        self.actions = list(actions)
        self.waits = 0

    def wait(self) -> bool:
        self.waits += 1
        if self.waits > len(self.actions):
            return False
        self.actions[self.waits - 1]()
        return True
