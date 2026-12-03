from contextlib import AbstractContextManager
from pathlib import Path


class FakeProjectLocks:
    """`ProjectLocks`: every `hold` call's `(root, name, timeout)` is kept in `holds`; then it raises `error` when one is
    set, holding nothing, else answers a handle to a held lock. Entering a handle adds one to `entered` and binds `None`;
    entering a handle a second time raises `RuntimeError` and changes nothing. Leaving a handle adds one to `released`
    and lets the body's exception through."""

    def __init__(self, error: BaseException | None = None) -> None:
        self.error = error
        self.holds: list[tuple[Path, str, float | None]] = []
        self.entered = 0
        self.released = 0

    def hold(self, root: Path, name: str, timeout: float | None) -> AbstractContextManager[None]:
        self.holds.append((root, name, timeout))
        if self.error is not None:
            raise self.error
        return _FakeHeld(self)


class _FakeHeld:
    """A handle of `FakeProjectLocks`: entered once, its exit counted on the fake."""

    def __init__(self, locks: FakeProjectLocks) -> None:
        self._locks = locks
        self._used = False

    def __enter__(self) -> None:
        if self._used:
            raise RuntimeError("this hold was already entered")
        self._used = True
        self._locks.entered += 1

    def __exit__(self, *exc: object) -> None:
        self._locks.released += 1
