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


@dataclass(frozen=True)
class UpdateCard:
    cwd: Path
    card_id: str
    title: str | None
    description: str | None
    status: str | None
    parent_id: str | None
    clear_parent: bool


@dataclass(frozen=True)
class DeleteCard:
    cwd: Path
    card_id: str
    cascade: bool
