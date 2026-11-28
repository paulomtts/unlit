from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None


@dataclass(frozen=True)
class ShowCard:
    cwd: Path
    card_id: str


@dataclass(frozen=True)
class ListCards:
    cwd: Path
    status: str | None
    parent_id: str | None
