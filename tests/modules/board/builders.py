import hashlib
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from uuid import UUID

from unlit.modules.board.contract import CardDetail, IssueDetail
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import (
    BlockedCard,
    Blocker,
    Card,
    Comment,
    Document,
    DocumentDetail,
    Issue,
    Owner,
    ProjectRecord,
    Reference,
    Rendered,
)

NOW = datetime(2026, 11, 28, 20, 10, 15, 123456, tzinfo=UTC)
AN_ID = UUID("7c9e6679-7425-40de-944b-e07fc1f90ae7")
OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
HOME = Owner(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home")
AWAY = Owner(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away")
C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2_ID = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
C3_ID = "c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3"
P1_ID = "d1d1d1d1-d1d1-4d1d-8d1d-d1d1d1d1d1d1"
F1_ID = "e1e1e1e1-e1e1-4e1e-8e1e-e1e1e1e1e1e1"
K1_ID = "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"
K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"
G1_ID = "a7a7a7a7-a7a7-4a7a-8a7a-a7a7a7a7a7a7"
UNKNOWN = "0a1b2c3d-4e5f-4a6b-8c7d-9e0f1a2b3c4d"
I1_ID = "91919191-9191-4919-8919-919191919191"
I2_ID = "92929292-9292-4929-8929-929292929292"
D1_ID = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
IA_ID = "9a9a9a9a-9a9a-49a9-89a9-9a9a9a9a9a9a"
DA_ID = "dadadada-dada-4ada-8ada-dadadadadada"
M1_ID = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
M2_ID = "e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8"
MA_ID = "eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea"
D2_ID = "d2d2d2d2-d2d2-4d2d-8d2d-d2d2d2d2d2d2"
D3_ID = "d3d3d3d3-d3d3-4d3d-8d3d-d3d3d3d3d3d3"
ROOT = Path("/r/home")
AWAY_ROOT = Path("/r/away")
HOME_RECORD = ProjectRecord(id=HOME.id, name=HOME.name, root_path=str(ROOT), created_at=OLD)
AWAY_RECORD = ProjectRecord(id=AWAY.id, name=AWAY.name, root_path=str(AWAY_ROOT), created_at=LATER)
NOTES = b"# Notes\n"
NOTES_HASH = hashlib.sha256(NOTES).hexdigest()
GONE = Blocker(id=GHOST, kind=None, project=None, title=None, status="not-found", released=False)
I1_OPEN = (AWAY.id, I1_ID, "issue", "An issue", "open")
I1_CLOSED = (AWAY.id, I1_ID, "issue", "An issue", "closed")
D1_DOC = (AWAY.id, D1_ID, "document", "Notes", None)


def a_card(
    id: str = C1_ID,
    title: str = "t",
    description: str | None = None,
    status: str = "todo",
    parent_id: str | None = None,
    created_at: str = OLD,
) -> Card:
    return Card(id=id, title=title, description=description, status=status, parent_id=parent_id, created_at=created_at,
                updated_at=created_at)


def a_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
             blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = (), refs: tuple[Reference, ...] = (),
             referenced_by: tuple[Reference, ...] = (), rendered: Rendered | None = None) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=card.status if status is None else status,
                      blockers=blockers, comments=comments, refs=refs, referenced_by=referenced_by, rendered=rendered)


def a_shown_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
                   blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = (), refs: tuple[Reference, ...] = (),
                   referenced_by: tuple[Reference, ...] = ()) -> CardDetail:
    """`a_detail` as `show` answers it when no text holds a link: the description and each comment body as stored."""
    detail = a_detail(card, children, owner, status, blockers, comments, refs, referenced_by)
    return replace(detail, rendered=Rendered(card.description or "", tuple(comment.body for comment in comments)))


def a_node(status: str = "todo", parent_id: str | None = None, blocked_by: tuple[str, ...] = (), owner: Owner = HOME,
           title: str = "t") -> Node:
    return Node(kind="card", title=title, owner=owner, status=status, parent_id=parent_id, blocked_by=blocked_by)


def an_issue(status: str, title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="issue", title=title, owner=owner, status=status)


def a_document(title: str = "t", owner: Owner = HOME) -> Node:
    return Node(kind="document", title=title, owner=owner, status=None)


def an_issue_value(
    id: str = I1_ID,
    title: str = "t",
    body: str | None = None,
    status: str = "open",
    close_reason: str | None = None,
    created_at: str = OLD,
    updated_at: str | None = None,
) -> Issue:
    return Issue(id=id, title=title, body=body, status=status, close_reason=close_reason, created_at=created_at,
                 updated_at=created_at if updated_at is None else updated_at)


def an_issue_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (), comments: tuple[Comment, ...] = (),
                    refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = (),
                    rendered: Rendered | None = None) -> IssueDetail:
    return IssueDetail(issue=issue, owner=owner, blocks=blocks, comments=comments, refs=refs, referenced_by=referenced_by,
                       rendered=rendered)


def a_viewed_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (), comments: tuple[Comment, ...] = (),
                    refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = ()) -> IssueDetail:
    """`an_issue_detail` as `show` answers it when no text holds a link: the body and each comment body as stored."""
    detail = an_issue_detail(issue, owner, blocks, comments, refs, referenced_by)
    return replace(detail, rendered=Rendered(issue.body or "", tuple(comment.body for comment in comments)))


def a_comment(id: str = M1_ID, entity_id: str = C1_ID, author: str = "bob", body: str = "b", created_at: str = OLD) -> Comment:
    return Comment(id=id, entity_id=entity_id, author=author, body=body, created_at=created_at)


def a_doc(id: str = D1_ID, source_path: str = "docs/notes.md", title: str | None = None, content_hash: str = NOTES_HASH,
          created_at: str = OLD, updated_at: str | None = None) -> Document:
    stem = PurePosixPath(source_path).stem
    return Document(id=id, title=stem if title is None else title, source_path=source_path, stem=stem, content_hash=content_hash,
                    created_at=created_at, updated_at=created_at if updated_at is None else updated_at)


def a_doc_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                 tags: tuple[str, ...] = (), refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = (),
                 rendered: Rendered | None = None) -> DocumentDetail:
    return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=tags, refs=refs,
                          referenced_by=referenced_by, rendered=rendered)


def a_displayed_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                       tags: tuple[str, ...] = (), refs: tuple[Reference, ...] = (),
                       referenced_by: tuple[Reference, ...] = ()) -> DocumentDetail:
    """`a_doc_detail` as `show` answers it when its content holds no link: the content as stored."""
    detail = a_doc_detail(document, state, content, owner, tags, refs, referenced_by)
    return replace(detail, rendered=Rendered(content or "", ()))
