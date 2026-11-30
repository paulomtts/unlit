from dataclasses import dataclass

from unlit.modules.board.contract.details import CardDetail, IssueDetail
from unlit.modules.board.domain.published import (
    CardTree,
    Comment,
    DocumentDetail,
    ImportReport,
    Owner,
    ProjectRecord,
    ProjectSnapshot,
    Reference,
    Replacement,
    TagCount,
)


@dataclass(frozen=True)
class Added:
    detail: CardDetail


@dataclass(frozen=True)
class Shown:
    detail: CardDetail


@dataclass(frozen=True)
class Listed:
    details: tuple[CardDetail, ...]


@dataclass(frozen=True)
class Updated:
    detail: CardDetail


@dataclass(frozen=True)
class Blocked:
    detail: CardDetail


@dataclass(frozen=True)
class Unblocked:
    detail: CardDetail


@dataclass(frozen=True)
class Grown:
    trees: tuple[CardTree, ...]


@dataclass(frozen=True)
class Ready:
    details: tuple[CardDetail, ...]


@dataclass(frozen=True)
class Outside:
    start: str


@dataclass(frozen=True)
class Missing:
    card_id: str


@dataclass(frozen=True)
class Foreign:
    card_id: str
    owner: Owner


@dataclass(frozen=True)
class Derived:
    pass


@dataclass(frozen=True)
class Invalid:
    status: str


@dataclass(frozen=True)
class Cyclic:
    card_id: str
    parent_id: str


@dataclass(frozen=True)
class Deleted:
    card_ids: tuple[str, ...]


@dataclass(frozen=True)
class Parental:
    card_id: str


@dataclass(frozen=True)
class Unknown:
    blocker_id: str


@dataclass(frozen=True)
class Unfit:
    kind: str


@dataclass(frozen=True)
class Looped:
    card_id: str
    blocker_id: str


@dataclass(frozen=True)
class Opened:
    detail: IssueDetail


@dataclass(frozen=True)
class Filed:
    details: tuple[IssueDetail, ...]


@dataclass(frozen=True)
class Revised:
    detail: IssueDetail


@dataclass(frozen=True)
class Absent:
    issue_id: str


@dataclass(frozen=True)
class Elsewhere:
    issue_id: str
    owner: Owner


@dataclass(frozen=True)
class Viewed:
    detail: IssueDetail


@dataclass(frozen=True)
class Closed:
    detail: IssueDetail


@dataclass(frozen=True)
class Unreasoned:
    reason: str


@dataclass(frozen=True)
class Reopened:
    detail: IssueDetail


@dataclass(frozen=True)
class Commented:
    comment: Comment


@dataclass(frozen=True)
class Thread:
    comments: tuple[Comment, ...]
    rendered: tuple[str, ...] = ()


@dataclass(frozen=True)
class Anonymous:
    pass


@dataclass(frozen=True)
class Nowhere:
    entity_id: str


@dataclass(frozen=True)
class Alien:
    entity_id: str
    kind: str
    owner: Owner


@dataclass(frozen=True)
class Mute:
    kind: str


@dataclass(frozen=True)
class Blank:
    pass


@dataclass(frozen=True)
class Erased:
    comment: Comment


@dataclass(frozen=True)
class Unheard:
    comment_id: str


@dataclass(frozen=True)
class Overseas:
    comment_id: str
    owner: Owner


@dataclass(frozen=True)
class Tracked:
    detail: DocumentDetail


@dataclass(frozen=True)
class Catalogued:
    details: tuple[DocumentDetail, ...]


@dataclass(frozen=True)
class Escaped:
    path: str
    root: str


@dataclass(frozen=True)
class Plain:
    path: str


@dataclass(frozen=True)
class Sourceless:
    path: str


@dataclass(frozen=True)
class Taken:
    source_path: str
    document_id: str


@dataclass(frozen=True)
class Ambiguous:
    stem: str
    source_path: str


@dataclass(frozen=True)
class Displayed:
    detail: DocumentDetail


@dataclass(frozen=True)
class Abroad:
    document_id: str
    owner: Owner


@dataclass(frozen=True)
class Amended:
    detail: DocumentDetail


@dataclass(frozen=True)
class Untracked:
    document_id: str


@dataclass(frozen=True)
class Restored:
    detail: DocumentDetail


@dataclass(frozen=True)
class Unbacked:
    document_id: str


@dataclass(frozen=True)
class Diverged:
    source_path: str


@dataclass(frozen=True)
class Tagged:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Untagged:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Labels:
    entity_id: str
    tags: tuple[str, ...]


@dataclass(frozen=True)
class Tally:
    counts: tuple[TagCount, ...]


@dataclass(frozen=True)
class Untaggable:
    kind: str


@dataclass(frozen=True)
class Malformed:
    tag: str


@dataclass(frozen=True)
class Referenced:
    entity_id: str
    refs: tuple[Reference, ...]


@dataclass(frozen=True)
class Unreferenced:
    entity_id: str
    refs: tuple[Reference, ...]


@dataclass(frozen=True)
class Reflexive:
    entity_id: str


@dataclass(frozen=True)
class Exported:
    snapshots: tuple[ProjectSnapshot, ...]


@dataclass(frozen=True)
class Imported:
    report: ImportReport


@dataclass(frozen=True)
class Unreadable:
    path: str
    reason: str


@dataclass(frozen=True)
class Corrupt:
    detail: str


@dataclass(frozen=True)
class Inconsistent:
    reason: str


@dataclass(frozen=True)
class Owned:
    entity_id: str
    owner: Owner


@dataclass(frozen=True)
class Repeated:
    comment_id: str
    owner: Owner | None


@dataclass(frozen=True)
class Occupied:
    replacements: tuple[Replacement, ...]


@dataclass(frozen=True)
class Held:
    recorded: ProjectRecord
    holder: ProjectRecord


@dataclass(frozen=True)
class Rootless:
    projects: tuple[ProjectRecord, ...]


AddCardResult = Added | Outside | Missing | Foreign | Unknown | Unfit
ShowCardResult = Shown | Viewed | Displayed | Outside | Missing | Escaped
ListCardsResult = Listed | Outside
UpdateCardResult = Updated | Outside | Missing | Foreign | Derived | Invalid | Cyclic
DeleteCardResult = Deleted | Outside | Missing | Foreign | Parental | Elsewhere | Abroad
BlockCardResult = Blocked | Outside | Missing | Foreign | Unknown | Unfit | Looped
UnblockCardResult = Unblocked | Outside | Missing | Foreign
ShowTreeResult = Grown | Outside | Missing | Foreign
NextCardsResult = Ready | Outside | Missing | Foreign
OpenIssueResult = Opened | Outside | Nowhere | Missing
ListIssuesResult = Filed | Outside | Invalid
UpdateIssueResult = Revised | Outside | Absent | Elsewhere
CloseIssueResult = Closed | Outside | Unreasoned | Absent | Elsewhere
ReopenIssueResult = Reopened | Outside | Absent | Elsewhere
AddCommentResult = Commented | Outside | Anonymous | Nowhere | Alien | Mute | Blank
ListCommentsResult = Thread | Outside | Nowhere | Alien
DeleteCommentResult = Erased | Outside | Unheard | Overseas
AddDocumentResult = Tracked | Outside | Escaped | Plain | Sourceless | Taken | Ambiguous | Malformed
ListDocumentsResult = Catalogued | Outside | Escaped | Malformed
UpdateDocumentResult = Amended | Outside | Untracked | Abroad | Escaped | Plain | Sourceless | Taken | Ambiguous
RestoreDocumentResult = Restored | Outside | Untracked | Abroad | Unbacked | Escaped | Diverged
AddTagsResult = Tagged | Outside | Nowhere | Alien | Untaggable | Malformed
RemoveTagsResult = Untagged | Outside | Nowhere | Alien | Untaggable | Malformed
ListTagsResult = Labels | Tally | Outside | Nowhere | Alien
AddRefResult = Referenced | Outside | Nowhere | Alien | Reflexive
RemoveRefResult = Unreferenced | Outside | Nowhere | Alien
ExportBoardResult = Exported | Outside | Escaped
ImportBoardResult = Imported | Unreadable | Corrupt | Inconsistent | Owned | Repeated | Occupied | Held | Rootless
