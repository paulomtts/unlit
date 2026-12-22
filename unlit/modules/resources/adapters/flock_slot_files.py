import contextlib
import os
import re
import threading
import weakref
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.domain.errors import SlotLocksUnavailable
from unlit.modules.resources.domain.limits import SlotKind

_SLOT_FILE = re.compile(r"[1-9][0-9]*\.lock")
_GATE_FILE = "gate.lock"


class FlockSlotFiles(SlotFiles):
    """The slots of each class as files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel frees a slot when its
    holder dies. `<folder>/<kind>/gate.lock` lets one claim of a class count and take at a time. Every other name in a
    class folder is neither counted nor claimed, and no file is ever deleted. Its methods may be called from several
    threads at once. A child forked from this process holds none of its slots and knows none of its holds."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder; registers the process's at-fork hook once, however many
        instances are built."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._holds: dict[int, tuple[SlotKind, int]] = {}
        self._last = 0
        _watch(self)

    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]:
        """Create `<folder>/<kind>/` when missing, take its `gate.lock` without waiting (`(None, None)`, nothing
        counted and `decide` not called, when another descriptor holds it), count the held slot files of the probe
        range, call `decide(running)` once, and on `True` keep the lowest free file (`max(span, highest file) + 1`
        when none is free; a missing file is created only when it is the one kept) as a new hold: `(hold, running)`.
        On `False`: `(None, running)` and no file kept. The gate lock is dropped whatever happens; what `decide` raises
        propagates with no file kept. Any `OSError` other than "held" raises `SlotLocksUnavailable(str(error))` with
        every descriptor of the call closed and no hold recorded."""
        folder = self._folder / kind
        try:
            folder.mkdir(parents=True, exist_ok=True)
            gate = self._flocks.open(folder / _GATE_FILE)
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error
        try:
            if not self._try_lock(gate):
                return None, None
            running, free = self._probe(folder, span, keep=True)
            granted = False
            try:
                granted = bool(decide(running))
            finally:
                if not granted and free is not None:
                    self._flocks.close(free)
            if not granted or free is None:
                return None, running
            with self._lock:
                self._last += 1
                self._holds[self._last] = (kind, free)
                return self._last, running
        finally:
            self._flocks.close(gate)

    def release(self, hold: int) -> bool:
        """Close the descriptor of `hold`, never unlocking it, and forget the hold: `True`. `False`, changing nothing,
        for a hold this instance does not know."""
        with self._lock:
            entry = self._holds.pop(hold, None)
        if entry is None:
            return False
        self._flocks.close(entry[1])
        return True

    def running(self, kind: SlotKind, span: int) -> int:
        """The held slot files of `<folder>/<kind>/` in the probe range, without the gate lock; 0 for a missing folder.
        Opens only files that exist, closes each probe at once, creates nothing. Any `OSError` other than "held" or a
        missing file raises `SlotLocksUnavailable(str(error))`."""
        running, _ = self._probe(self._folder / kind, span, keep=False)
        return running

    def held(self, kind: SlotKind) -> int:
        """The holds of the class `kind` given and not released or forgotten; touches no file."""
        with self._lock:
            return sum(1 for held_kind, _ in self._holds.values() if held_kind == kind)

    def leave_inherited_holds(self) -> None:
        """In a child just forked from this process: close the descriptor of every hold, ignoring an `OSError` and
        never unlocking, and forget every hold, so the parent's slots stay held by the parent alone."""
        self._lock = threading.Lock()
        for _, fd in list(self._holds.values()):
            with contextlib.suppress(OSError):
                os.close(fd)
        self._holds.clear()

    def _probe(self, folder: Path, span: int, keep: bool) -> tuple[int, int | None]:
        running = 0
        free: int | None = None
        try:
            top = max(span, _highest(folder))
            n = 0
            while n < top or (keep and free is None):
                n += 1
                fd = self._open(folder / f"{n}.lock", create=keep and free is None)
                if fd is None:
                    continue
                try:
                    taken = self._try_lock(fd)
                except BaseException:
                    self._flocks.close(fd)
                    raise
                if not taken:
                    running += 1
                    self._flocks.close(fd)
                elif keep and free is None:
                    free = fd
                else:
                    self._flocks.close(fd)
        except BaseException:
            if free is not None:
                self._flocks.close(free)
            raise
        return running, free

    def _open(self, path: Path, create: bool) -> int | None:
        try:
            return self._flocks.open(path) if create else os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError as error:
            if create:
                raise SlotLocksUnavailable(str(error)) from error
            return None
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error

    def _try_lock(self, fd: int) -> bool:
        try:
            return self._flocks.try_lock(fd)
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error


def _highest(folder: Path) -> int:
    try:
        names = os.listdir(folder)
    except FileNotFoundError:
        return 0
    except OSError as error:
        raise SlotLocksUnavailable(str(error)) from error
    return max((int(name.removesuffix(".lock")) for name in names if _SLOT_FILE.fullmatch(name)), default=0)


_INSTANCES: "weakref.WeakSet[FlockSlotFiles]" = weakref.WeakSet()
_WATCHING = threading.Lock()
_hooked = False


def _watch(files: FlockSlotFiles) -> None:
    global _hooked
    with _WATCHING:
        if not _hooked:
            os.register_at_fork(after_in_child=_after_fork_in_child)
            _hooked = True
        _INSTANCES.add(files)


def _after_fork_in_child() -> None:
    for files in list(_INSTANCES):
        files.leave_inherited_holds()
