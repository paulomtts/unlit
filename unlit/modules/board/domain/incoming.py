from dataclasses import dataclass

from unlit.modules.board.domain.published import Card, Comment, Document, EntityTag, Issue, ProjectRecord, StoredRef


@dataclass(frozen=True)
class IncomingCard:
    """A card read from a snapshot: the card as it is to be stored (its parent the node it was nested in, a `blocked`
    status read as `todo`) and the ids it is blocked by, in the snapshot's order."""

    card: Card
    blocked_by: tuple[str, ...]


@dataclass(frozen=True)
class IncomingDocument:
    """A document read from a snapshot: the document as it is to be stored and the text of its backup, `None` when the
    snapshot carries none."""

    document: Document
    content: str | None


@dataclass(frozen=True)
class IncomingEntry:
    """One project entry read from a snapshot, every record checked: the project as recorded, `None` when the snapshot
    records none (format 1, a tree list), its cards each before its children (depth first, in the snapshot's order),
    its issues, documents, comments and tags, and its `explicit` references, each in the snapshot's order."""

    project: ProjectRecord | None
    cards: tuple[IncomingCard, ...]
    issues: tuple[Issue, ...]
    documents: tuple[IncomingDocument, ...]
    comments: tuple[Comment, ...]
    tags: tuple[EntityTag, ...]
    refs: tuple[StoredRef, ...]

    def entity_ids(self) -> tuple[str, ...]:
        """The ids of its cards, then of its issues, then of its documents, each in its order."""
        return (*(item.card.id for item in self.cards), *(issue.id for issue in self.issues),
                *(item.document.id for item in self.documents))


@dataclass(frozen=True)
class PlacedEntry:
    """Where an import puts one entry: the project it lands in, as the registry stores it or is to store it, whether
    the import registers that project, and the entry."""

    target: ProjectRecord
    registered: bool
    entry: IncomingEntry
