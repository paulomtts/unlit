from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None
