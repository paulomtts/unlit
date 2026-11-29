from collections.abc import Iterator, Mapping
from pathlib import PurePosixPath

from unlit.modules.board.application.logic.document_content import content_hash
from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry
from unlit.modules.board.domain.published import Card, Comment, Document, EntityTag, Issue, ProjectRecord, StoredRef

_RECORD = ("id", "title", "status", "created_at", "updated_at")


def incoming_entry(entry: Mapping[str, object]) -> IncomingEntry:
    """The records of the snapshot entry `entry`, whose `project`, when it has one, is already checked, read in file
    order: the project as recorded, `None` when there is no `project` key (format 1, a tree); the cards depth first,
    then the issues, documents, comments, tags and references, a list the entry lacks read as empty, each record's keys
    in a fixed order, unknown keys ignored. A card nests in its parent and a `blocked` one reads `todo`; a document's
    stem is its path's and its hash that of its content, or the recorded one without content; a reference whose origin
    is neither absent nor `explicit` is skipped unread. The first list, record, key or value of the wrong JSON type, or
    key missing, is `SnapshotMalformed` with `brd`'s `KeyError` or `TypeError` text."""
    project = entry.get("project")
    record = None if project is None else ProjectRecord(id=project["id"], name=project["name"], root_path=project["root_path"],
                                                        created_at=project["created_at"])
    cards = tuple(_cards(_listed(entry.get("cards", []), "cards"), None))
    issues = tuple(_issue(_object(item, "issue")) for item in _listed(entry.get("issues", []), "issues"))
    documents = tuple(_document(_object(item, "document")) for item in _listed(entry.get("documents", []), "documents"))
    comments = tuple(_comment(_object(item, "comment")) for item in _listed(entry.get("comments", []), "comments"))
    tags = tuple(_tag(_object(item, "tag")) for item in _listed(entry.get("tags", []), "tags"))
    refs = tuple(ref for ref in (_ref(_object(item, "ref")) for item in _listed(entry.get("refs", []), "refs")) if ref is not None)
    return IncomingEntry(project=record, cards=cards, issues=issues, documents=documents, comments=comments, tags=tags, refs=refs)


def _cards(nodes: list[object], parent_id: str | None) -> Iterator[IncomingCard]:
    for value in nodes:
        node = _object(value, "card")
        card_id, title, status, created_at, updated_at = (_required(node, "card", key) for key in _RECORD)
        description = _optional(node, "card", "description")
        blocked_by = tuple(_string(item) for item in _listed(node.get("blocked_by", []), "card blocked_by"))
        children = _listed(node.get("children", []), "card children")
        stored = "todo" if status == "blocked" else status
        yield IncomingCard(Card(card_id, title, description, stored, parent_id, created_at, updated_at), blocked_by)
        yield from _cards(children, card_id)


def _issue(record: Mapping[str, object]) -> Issue:
    issue_id, title, status, created_at, updated_at = (_required(record, "issue", key) for key in _RECORD)
    body, close_reason = _optional(record, "issue", "body"), _optional(record, "issue", "close_reason")
    return Issue(issue_id, title, body, status, close_reason, created_at, updated_at)


def _document(record: Mapping[str, object]) -> IncomingDocument:
    keys = ("id", "title", "source_path", "created_at", "updated_at")
    document_id, title, source_path, created_at, updated_at = (_required(record, "document", key) for key in keys)
    content = _optional(record, "document", "content")
    digest = _required(record, "document", "content_hash") if content is None else content_hash(content.encode("utf-8"))
    stem = PurePosixPath(source_path).stem
    return IncomingDocument(Document(document_id, title, source_path, stem, digest, created_at, updated_at), content)


def _comment(record: Mapping[str, object]) -> Comment:
    keys = ("id", "entity_id", "author", "body", "created_at")
    comment_id, entity_id, author, body, created_at = (_required(record, "comment", key) for key in keys)
    return Comment(comment_id, entity_id, author, body, created_at)


def _tag(record: Mapping[str, object]) -> EntityTag:
    return EntityTag(_required(record, "tag", "entity_id"), _required(record, "tag", "tag"))


def _ref(record: Mapping[str, object]) -> StoredRef | None:
    if record.get("origin", "explicit") != "explicit":
        return None
    return StoredRef(_required(record, "ref", "src_id"), _required(record, "ref", "dst_id"), "explicit")


def _listed(value: object, where: str) -> list[object]:
    if not isinstance(value, list):
        raise SnapshotMalformed(f"malformed snapshot: TypeError: {where} must be a list, got {type(value).__name__}")
    return value


def _object(value: object, kind: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise SnapshotMalformed(f"malformed snapshot: TypeError: {kind} must be an object, got {type(value).__name__}")
    return value


def _required(record: Mapping[str, object], kind: str, key: str) -> str:
    if key not in record:
        raise SnapshotMalformed(f"malformed snapshot: KeyError: {key!r}")
    value = record[key]
    if not isinstance(value, str):
        raise SnapshotMalformed(f"malformed snapshot: TypeError: {kind} {key} must be a string, got {type(value).__name__}")
    return value


def _optional(record: Mapping[str, object], kind: str, key: str) -> str | None:
    value = record.get(key)
    if value is not None and not isinstance(value, str):
        raise SnapshotMalformed(f"malformed snapshot: TypeError: {kind} {key} must be a string or null, got {type(value).__name__}")
    return value


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise SnapshotMalformed(f"malformed snapshot: TypeError: card blocked_by must hold strings, got {type(value).__name__}")
    return value
