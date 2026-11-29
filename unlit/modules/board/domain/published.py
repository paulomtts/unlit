from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    """A card: its fields, in this order, open the card detail the commands show."""

    id: str
    title: str
    description: str | None
    status: str
    parent_id: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Owner:
    """The project that owns a card, as `show` names it."""

    id: str
    name: str


@dataclass(frozen=True)
class Blocker:
    """One entry of a card's `blockers`: the blocker's id, its kind (`card`, `issue` or `document`), the project that
    owns it, its title, its status, and whether it has released the card. A card shows its derived status and is
    released by the derived rule; an issue shows `open` or `closed` and is released once closed; a document shows no
    status and is always released; an id that is not found has no kind, project or title, shows `not-found` and is
    never released."""

    id: str
    kind: str | None
    project: Owner | None
    title: str | None
    status: str | None
    released: bool


@dataclass(frozen=True)
class Comment:
    """A comment on a card or an issue: its fields, in this order, open the comment object the commands show. `body` is
    the text exactly as given; `created_at` is an ISO timestamp."""

    id: str
    entity_id: str
    author: str
    body: str
    created_at: str


@dataclass(frozen=True)
class Reference:
    """One entry of a detail's `refs` or `referenced_by`: the other entity's id, its kind (`card`, `issue` or
    `document`) and its title, whichever project owns it, both `None` when that id is no entity (its project was
    forgotten), and the reference's origin, `explicit` or `link`."""

    id: str
    kind: str | None
    title: str | None
    origin: str


@dataclass(frozen=True)
class Rendered:
    """A detail's texts as `show` prints them, each link rewritten by its target's title or marked unresolved: the
    entity's own text (a card's description, an issue's body, a document's content; `""` when there is none) and the
    body of each of its comments, in the order of its `comments`."""

    body: str
    comments: tuple[str, ...]


@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back), its blockers, ascending by id, its
    comments, oldest first, the references it makes (`refs`) and those made to it from any project (`referenced_by`),
    each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with their links
    rendered (`rendered`); `None` from any other command."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None


@dataclass(frozen=True)
class CardTree:
    """One node of the board's tree: the card as stored, its derived status, its blockers ascending by id, and the trees
    of its children oldest first."""

    card: Card
    status: str
    blockers: tuple[Blocker, ...]
    children: tuple["CardTree", ...]


@dataclass(frozen=True)
class Issue:
    """An issue: its fields, in this order, open the issue detail the commands show. `body` and `close_reason` are
    `None` when not set; `status` is `open` or `closed`."""

    id: str
    title: str
    body: str | None
    status: str
    close_reason: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class BlockedCard:
    """A card an issue blocks: its id and its title, whichever project owns it."""

    id: str
    title: str


@dataclass(frozen=True)
class IssueDetail:
    """What the issue commands answer: the issue as stored, the project that owns it, the cards it blocks, ascending by
    card id, its comments, oldest first, the references it makes (`refs`) and those made to it from any project
    (`referenced_by`), each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with
    their links rendered (`rendered`); `None` from any other command."""

    issue: Issue
    owner: Owner
    blocks: tuple[BlockedCard, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None


@dataclass(frozen=True)
class Document:
    """A document: a Markdown file inside its project's root. Its fields, in this order, open the document summary the
    commands show, `stem` and `content_hash` aside. `source_path` is the file's path relative to the root, in POSIX
    form; `stem` its name without the suffix; `content_hash` the lowercase hex SHA-256 of its bytes; `created_at` and
    `updated_at` are ISO timestamps."""

    id: str
    title: str
    source_path: str
    stem: str
    content_hash: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class DocumentDetail:
    """What the document commands answer: the document as stored once synced, its state (`ok`, `updated`, `missing` or
    `lost`), its text (the source's, the backup's when the source is gone, `None` when both are), the project that owns
    it, its tags, ascending, the references it makes (`refs`) and those made to it from any project (`referenced_by`),
    each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with their links
    rendered (`rendered`); `None` from any other command."""

    document: Document
    state: str
    content: str | None
    owner: Owner
    tags: tuple[str, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None


@dataclass(frozen=True)
class TagCount:
    """One entry of the project's tag list: a tag, and how many entities of the project hold it."""

    tag: str
    count: int


@dataclass(frozen=True)
class ProjectRecord:
    """A registered project as the registry stores it: its fields, in this order, are the keys `projects` shows;
    `root_path` as stored, not made real."""

    id: str
    name: str
    root_path: str
    created_at: str


@dataclass(frozen=True)
class EntityTag:
    """One stored tag: the id of the entity holding it, and the tag."""

    entity_id: str
    tag: str


@dataclass(frozen=True)
class StoredRef:
    """One stored reference: its source's id, its target's id, of any project or of none, and its origin, `explicit`
    or `link`."""

    src_id: str
    dst_id: str
    origin: str


@dataclass(frozen=True)
class ProjectSnapshot:
    """One project's entry of an export: the project as registered, the trees of its cards, its issues, its documents
    as stored once synced, then the comments, the tags and the `explicit` references of the entities it owns, each in
    the order the export lists them."""

    project: ProjectRecord
    cards: tuple[CardTree, ...]
    issues: tuple[Issue, ...]
    documents: tuple[DocumentDetail, ...]
    comments: tuple[Comment, ...]
    tags: tuple[EntityTag, ...]
    refs: tuple[StoredRef, ...]


@dataclass(frozen=True)
class Removed:
    """Four counts of a project's contents: its cards (nested ones included), issues, documents and comments on them. In
    an import's report line, what the import removed from a project whose contents it replaced, all zero when it
    replaced nothing; in a `Replacement`, what the project holds before the import and what its entry brings."""

    cards: int
    issues: int
    documents: int
    comments: int


@dataclass(frozen=True)
class Replacement:
    """A registered project an import would replace because it is not empty: its registry record, what it holds now
    (`removed`) and what the snapshot's entry brings in its place (`added`)."""

    project: ProjectRecord
    removed: Removed
    added: Removed


@dataclass(frozen=True)
class ImportedProject:
    """One project's line of an import's report: the project as the registry stores it after the import, whether the
    import registered it, how many entities it imported (`cards + issues + documents`), how many of each kind and how
    many comments, and what it removed."""

    project: ProjectRecord
    registered: bool
    imported: int
    cards: int
    issues: int
    documents: int
    comments: int
    removed: Removed


@dataclass(frozen=True)
class ImportReport:
    """What an import answers: the sums over its projects, each project's line, and how many blocker ids and `explicit`
    reference targets of the snapshot name no entity of any project once it is written, each occurrence counted."""

    imported: int
    cards: int
    issues: int
    documents: int
    comments: int
    projects: tuple[ImportedProject, ...]
    not_found_edges: int
