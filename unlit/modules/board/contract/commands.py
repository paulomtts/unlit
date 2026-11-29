from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AddCard:
    cwd: Path
    title: str
    description: str | None
    parent_id: str | None
    blocked_by: tuple[str, ...]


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


@dataclass(frozen=True)
class BlockCard:
    cwd: Path
    card_id: str
    blocker_id: str


@dataclass(frozen=True)
class UnblockCard:
    cwd: Path
    card_id: str
    blocker_id: str


@dataclass(frozen=True)
class ShowTree:
    cwd: Path
    card_id: str | None


@dataclass(frozen=True)
class NextCards:
    cwd: Path
    limit: int | None
    parent_id: str | None


@dataclass(frozen=True)
class OpenIssue:
    cwd: Path
    title: str
    body: str | None
    blocks: tuple[str, ...]
    refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListIssues:
    cwd: Path
    status: str | None


@dataclass(frozen=True)
class UpdateIssue:
    cwd: Path
    issue_id: str
    title: str | None
    body: str | None


@dataclass(frozen=True)
class CloseIssue:
    cwd: Path
    issue_id: str
    reason: str


@dataclass(frozen=True)
class ReopenIssue:
    cwd: Path
    issue_id: str


@dataclass(frozen=True)
class AddComment:
    cwd: Path
    entity_id: str
    body: str
    author: str | None


@dataclass(frozen=True)
class ListComments:
    cwd: Path
    entity_id: str


@dataclass(frozen=True)
class DeleteComment:
    cwd: Path
    comment_id: str


@dataclass(frozen=True)
class AddDocument:
    cwd: Path
    path: Path
    title: str | None
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class ListDocuments:
    cwd: Path
    missing: bool
    tags: tuple[str, ...] = ()


@dataclass(frozen=True)
class UpdateDocument:
    cwd: Path
    document_id: str
    path: Path | None
    title: str | None


@dataclass(frozen=True)
class RestoreDocument:
    cwd: Path
    document_id: str
    force: bool


@dataclass(frozen=True)
class AddTags:
    cwd: Path
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class RemoveTags:
    cwd: Path
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class ListTags:
    cwd: Path
    entity_id: str | None


@dataclass(frozen=True)
class AddRef:
    cwd: Path
    src_id: str
    dst_id: str


@dataclass(frozen=True)
class RemoveRef:
    cwd: Path
    src_id: str
    dst_id: str


@dataclass(frozen=True)
class ExportBoard:
    cwd: Path
    everything: bool


@dataclass(frozen=True)
class ImportBoard:
    cwd: Path
    file: Path
    replace: tuple[str, ...] = ()
