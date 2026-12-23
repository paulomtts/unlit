"""Test support: the ring's size and records in the tests, and the bodies a child forked by `fork_session` runs
against the ring."""
import os
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_sample_ring import FlockSampleRing

RECORD_SIZE = 64
"""The bytes of one record in the tests."""

SIZE = 240 * RECORD_SIZE
"""The bytes of the ring in the tests: 240 records of 64 bytes."""


def record(n: int) -> bytes:
    """The record `n` of the tests: `RECORD_SIZE` bytes of value `n`."""
    return bytes([n]) * RECORD_SIZE


def at(n: int) -> int:
    """The offset of record `n`."""
    return n * RECORD_SIZE


def ring(path: Path) -> FlockSampleRing:
    """A new `FlockSampleRing` of `SIZE` bytes on `path`, with its own `FlockFiles`."""
    return FlockSampleRing(path, FlockFiles(), SIZE)


def append_second(path: Path) -> None:
    """Append `record(2)` after `record(1)` to the ring at `path` from a new ring; raise when the file does not hold
    `record(1)` or the lock is not taken."""

    def after_the_first(data: bytes) -> tuple[int, bytes]:
        if data[at(1) : at(2)] != record(1):
            raise AssertionError("the ring does not hold record 1")
        return at(2), record(2)

    if not ring(path).append(after_the_first):
        raise AssertionError("the ring's lock was not taken")


def hold_the_lock(path: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, then append to the ring at `path` with an `edit` that writes one byte to `ready_w` and blocks on
    reading one byte of `hold_r`, so the lock stays held until the process is killed or `hold` closes."""
    os.close(hold_w)

    def block(data: bytes) -> tuple[int, bytes]:
        os.write(ready_w, b"r")
        os.read(hold_r, 1)
        return at(1), record(1)

    ring(path).append(block)
