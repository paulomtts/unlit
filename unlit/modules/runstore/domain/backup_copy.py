from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class BackupCopy:
    """The copy a backup wrote: its absolute path and its size in bytes."""

    path: Path
    size_bytes: int
