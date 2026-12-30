import contextlib
import itertools
import os
import re
import threading
import weakref
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable
from unlit.modules.resources.domain.limits import SlotKind

_TICKET_NAME = re.compile(r"[1-9][0-9]*\.lock")


class FlockSlotLine(SlotLine):
    """The line of each class as ticket files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel drops a ticket's lock
    when its holder dies. Every other name in a class folder is not a ticket and is never removed; a ticket file is
    removed only by `ahead`, below the asker's number, once its lock was obtained (dead). Its methods may be called
    from several threads at once. A child forked from this process holds none of its tickets and knows none of them."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder; the instance is watched by the process's one at-fork
        hook."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._tickets: dict[tuple[SlotKind, int], int] = {}
        _watch(self)

    def take(self, kind: SlotKind) -> int:
        """Create `<folder>/<kind>/` when missing, create and lock `<n>.lock` with `n` one above the highest ticket name
        of that folder and the highest ticket of `kind` this instance holds, and answer `n`; two threads never answer
        the same `n`. Raises `SlotLineUnavailable`, with nothing recorded and every descriptor of the call closed:
        `str(error)` for any `OSError`, or a text naming the file when another descriptor holds it."""
        folder = self._folder / kind
        with self._lock:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / f"{self._next(kind, folder)}.lock"
                fd = self._flocks.open(path)
            except OSError as error:
                raise SlotLineUnavailable(str(error)) from error
            try:
                taken = self._flocks.try_lock(fd)
            except OSError as error:
                _close(self._flocks, fd)
                raise SlotLineUnavailable(str(error)) from error
            if not taken:
                _close(self._flocks, fd)
                raise SlotLineUnavailable(f"{path} is held by another descriptor")
            ticket = int(path.stem)
            self._tickets[(kind, ticket)] = fd
            return ticket

    def ahead(self, kind: SlotKind, ticket: int | None) -> int:
        """Count the ticket names of `<folder>/<kind>/` whose number is below `ticket` (every one for `None`) and that
        are alive: one of `kind` this instance holds, with no probe, or one whose file, opened read-only and closed on
        `exec`, is locked by another descriptor. A ticket whose lock the probe obtains is dead: not counted, and its
        file unlinked, ignoring an `OSError`; a file gone before its open is not counted. Names at or above `ticket`
        and names that are not tickets are never opened. 0, creating nothing, for a missing folder. Raises
        `SlotLineUnavailable` with `str(error)` for an `OSError` of the listing, of an open or of a probe; every
        probe's descriptor is closed."""
        folder = self._folder / kind
        with self._lock:
            try:
                names = os.listdir(folder)
            except FileNotFoundError:
                return 0
            except OSError as error:
                raise SlotLineUnavailable(str(error)) from error
            numbers = (int(name[: -len(".lock")]) for name in names if _TICKET_NAME.fullmatch(name))
            below = (n for n in numbers if ticket is None or n < ticket)
            return sum(1 for n in below if (kind, n) in self._tickets or self._alive(folder / f"{n}.lock"))

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the descriptor of the ticket, never unlocking it and ignoring an `OSError`, and forget it: `True`.
        `False`, closing nothing, for a ticket of `kind` this instance does not hold. The file stays."""
        with self._lock:
            fd = self._tickets.pop((kind, ticket), None)
        if fd is None:
            return False
        _close(self._flocks, fd)
        return True

    def leave_inherited_tickets(self) -> None:
        """In a child just forked from this process: close the descriptor of every ticket, ignoring an `OSError` and
        never unlocking, and forget every ticket, so the parent's tickets stay held by the parent alone."""
        self._lock = threading.Lock()
        for fd in list(self._tickets.values()):
            with contextlib.suppress(OSError):
                os.close(fd)
        self._tickets.clear()

    def _next(self, kind: SlotKind, folder: Path) -> int:
        held = (n for held_kind, n in self._tickets if held_kind == kind)
        named = (int(name[: -len(".lock")]) for name in os.listdir(folder) if _TICKET_NAME.fullmatch(name))
        return 1 + max(itertools.chain(held, named), default=0)

    def _alive(self, path: Path) -> bool:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError:
            return False
        except OSError as error:
            raise SlotLineUnavailable(str(error)) from error
        try:
            taken = self._flocks.try_lock(fd)
            if taken:
                with contextlib.suppress(OSError):
                    os.unlink(path)
        except OSError as error:
            raise SlotLineUnavailable(str(error)) from error
        finally:
            _close(self._flocks, fd)
        return not taken


def _close(flocks: FlockFiles, fd: int) -> None:
    with contextlib.suppress(OSError):
        flocks.close(fd)


_INSTANCES: "weakref.WeakSet[FlockSlotLine]" = weakref.WeakSet()


def _watch(line: FlockSlotLine) -> None:
    _INSTANCES.add(line)


def _after_fork_in_child() -> None:
    for line in list(_INSTANCES):
        line.leave_inherited_tickets()


os.register_at_fork(after_in_child=_after_fork_in_child)
