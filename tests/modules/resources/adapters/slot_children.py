"""Test support: the bodies a child forked by `fork_session` runs against the slot files."""
import os
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles


def hold_a_slot(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, claim an `agent` slot in `folder` through new slot files, write one byte to `ready_w` and block
    on reading one byte of `hold_r`, so the slot stays held until the process is killed or `hold` closes. Raise when
    the claim is not granted."""
    os.close(hold_w)
    files = FlockSlotFiles(folder, FlockFiles())
    hold, _ = files.claim("agent", 4, lambda running: True)
    if hold is None:
        raise AssertionError("the child's claim was not granted")
    os.write(ready_w, b"r")
    os.read(hold_r, 1)


def report_the_parents_hold(files: FlockSlotFiles, hold: int, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, write two bytes to `ready_w`, `files.held("agent")` and `files.release(hold)` as 0 or 1, and
    block on reading one byte of `hold_r`."""
    os.close(hold_w)
    os.write(ready_w, bytes([files.held("agent"), int(files.release(hold))]))
    os.read(hold_r, 1)
