import hashlib

import pytest

from unlit.modules.board.application.logic.incoming_entry import incoming_entry
from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry
from unlit.modules.board.domain.published import Card, Comment, Document, EntityTag, Issue, ProjectRecord, StoredRef

OLD = "2026-01-02T03:04:05.000006+00:00"
LATER = "2026-02-03T04:05:06.000007+00:00"
PROJECT = {"id": "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", "name": "source", "root_path": "/r/source", "created_at": OLD}
RECORD = ProjectRecord(id=PROJECT["id"], name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
C3 = "c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
NOTES_HASH = hashlib.sha256(b"# Notes\n").hexdigest()


def _node(card_id: str = C1, **more) -> dict:
    return {"id": card_id, "title": "t", "description": None, "status": "todo", "blocked_by": [], "created_at": OLD,
            "updated_at": LATER, "children": [], **more}


def _issue(**more) -> dict:
    return {"id": I1, "title": "Bug", "body": None, "status": "open", "close_reason": None, "created_at": OLD, "updated_at": LATER,
            **more}


def _document(**more) -> dict:
    return {"id": D1, "title": "Notes", "source_path": "docs/notes.md", "content": "# Notes\n", "content_hash": "stale",
            "created_at": OLD, "updated_at": LATER, **more}


def _comment(**more) -> dict:
    return {"id": M1, "entity_id": C1, "author": "claude", "body": "a note", "created_at": OLD, **more}


def _entry(**more) -> dict:
    return {"project": dict(PROJECT), "cards": [], "issues": [], "documents": [], "comments": [], "tags": [], "refs": [], **more}


def _without(record: dict, key: str) -> dict:
    return {name: value for name, value in record.items() if name != key}


def _card(card_id: str = C1, parent_id: str | None = None, status: str = "todo", blocked_by: tuple[str, ...] = ()) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, status, parent_id, OLD, LATER), blocked_by)


def _empty(project: ProjectRecord | None = RECORD, **more) -> IncomingEntry:
    lists = {"cards": (), "issues": (), "documents": (), "comments": (), "tags": (), "refs": (), **more}
    return IncomingEntry(project=project, **lists)


@pytest.mark.parametrize("entry, detail", [
    pytest.param(_entry(cards=5), "malformed snapshot: TypeError: cards must be a list, got int", id="cards not a list"),
    pytest.param(_entry(cards=["not a node"]), "malformed snapshot: TypeError: card must be an object, got str",
                 id="a card that is not an object"),
    pytest.param(_entry(cards=[_without(_node(), "title")]), "malformed snapshot: KeyError: 'title'",
                 id="a card without title keeps brd's KeyError text (brd test_snapshot.py:230)"),
    pytest.param(_entry(cards=[_node(title={"x": 1})]), "malformed snapshot: TypeError: card title must be a string, got dict",
                 id="a card title that is an object"),
    pytest.param(_entry(cards=[_node(title=5)]), "malformed snapshot: TypeError: card title must be a string, got int",
                 id="a card title that is a number is refused, not stored as text"),
    pytest.param(_entry(cards=[_node(title=True)]), "malformed snapshot: TypeError: card title must be a string, got bool",
                 id="a card title that is true is named bool"),
    pytest.param(_entry(cards=[_node(title=None)]), "malformed snapshot: TypeError: card title must be a string, got NoneType",
                 id="a null card title is refused up front"),
    pytest.param(_entry(cards=[_node(description=5)]),
                 "malformed snapshot: TypeError: card description must be a string or null, got int", id="a card description number"),
    pytest.param(_entry(cards=[_node(blocked_by="x")]), "malformed snapshot: TypeError: card blocked_by must be a list, got str",
                 id="blocked_by not a list"),
    pytest.param(_entry(cards=[_node(blocked_by=[5])]), "malformed snapshot: TypeError: card blocked_by must hold strings, got int",
                 id="blocked_by holding a number"),
    pytest.param(_entry(cards=[_node(children=5)]), "malformed snapshot: TypeError: card children must be a list, got int",
                 id="children not a list"),
    pytest.param(_entry(cards=[_node(children=[_node(C2, title=5)])], issues=[_without(_issue(), "id")]),
                 "malformed snapshot: TypeError: card title must be a string, got int",
                 id="the first failing record in file order wins: a bad child before a bad issue"),
    pytest.param(_entry(issues="x"), "malformed snapshot: TypeError: issues must be a list, got str", id="issues not a list"),
    pytest.param(_entry(issues=[_without(_issue(), "title")]), "malformed snapshot: KeyError: 'title'", id="an issue without title"),
    pytest.param(_entry(issues=[_issue(close_reason=5)]),
                 "malformed snapshot: TypeError: issue close_reason must be a string or null, got int", id="an issue close_reason number"),
    pytest.param(_entry(documents=[_document(content=3)]),
                 "malformed snapshot: TypeError: document content must be a string or null, got int", id="a document content number"),
    pytest.param(_entry(documents=[_without(_document(content=None), "content_hash")]), "malformed snapshot: KeyError: 'content_hash'",
                 id="a document with null content and no content_hash"),
    pytest.param(_entry(documents=[_document(content=None, content_hash=None)]),
                 "malformed snapshot: TypeError: document content_hash must be a string, got NoneType",
                 id="a document with null content and a null content_hash"),
    pytest.param(_entry(documents=[_document(source_path=5)]),
                 "malformed snapshot: TypeError: document source_path must be a string, got int", id="a document source_path number"),
    pytest.param(_entry(comments=[_without(_comment(), "body")]), "malformed snapshot: KeyError: 'body'", id="a comment without body"),
    pytest.param(_entry(tags=[{"entity_id": C1, "tag": 5}]), "malformed snapshot: TypeError: tag tag must be a string, got int",
                 id="a tag that is a number"),
    pytest.param(_entry(refs=[{"src_id": C1, "origin": "explicit"}]), "malformed snapshot: KeyError: 'dst_id'",
                 id="an explicit ref without dst_id"),
    pytest.param(_entry(refs=[{"src_id": C1}]), "malformed snapshot: KeyError: 'dst_id'", id="a ref without origin is explicit"),
    pytest.param(_entry(refs=[5]), "malformed snapshot: TypeError: ref must be an object, got int", id="a ref that is not an object"),
    pytest.param(_entry(refs="x"), "malformed snapshot: TypeError: refs must be a list, got str", id="refs not a list"),
    pytest.param({"cards": 5}, "malformed snapshot: TypeError: cards must be a list, got int",
                 id="a format 1 cards that is no list (brd test_snapshot.py:230)"),
    pytest.param({"cards": [_without(_node(), "title")]}, "malformed snapshot: KeyError: 'title'",
                 id="a format 1 card without title (brd test_snapshot.py:230)"),
    pytest.param({"comments": [_without(_comment(), "body")]}, "malformed snapshot: KeyError: 'body'",
                 id="a format 1 record is checked as a format 2 one"),
])
def test_incoming_entry_refuses(entry, detail):
    with pytest.raises(SnapshotMalformed) as raised:
        incoming_entry(entry)
    assert raised.value.detail == detail


@pytest.mark.parametrize("entry, expected", [
    pytest.param(_entry(), _empty(), id="an empty entry is its project and six empty lists"),
    pytest.param(_entry(cards=[_node(C1, children=[_node(C2, status="blocked", blocked_by=[I1, GHOST], children=[_node(C3)])])]),
                 _empty(cards=(_card(C1), _card(C2, C1, "todo", (I1, GHOST)), _card(C3, C2))),
                 id="nesting gives each child its parent, depth first, and a nested blocked child is stored todo"),
    pytest.param(_entry(cards=[{"id": C1, "title": "t", "status": "done", "created_at": OLD, "updated_at": LATER}]),
                 _empty(cards=(IncomingCard(Card(C1, "t", None, "done", None, OLD, LATER), ()),)),
                 id="absent description, blocked_by and children read as null and empty"),
    pytest.param(_entry(cards=[_node(blockers=[{"id": GHOST}], extra=1)], documents=[_document(stem="other")]),
                 _empty(cards=(_card(),), documents=(IncomingDocument(Document(D1, "Notes", "docs/notes.md", "notes", NOTES_HASH, OLD,
                                                                               LATER), "# Notes\n"),)),
                 id="unknown keys are ignored, an exported stem among them"),
    pytest.param(_entry(issues=[{"id": I1, "title": "Bug", "status": "closed", "created_at": OLD, "updated_at": LATER}]),
                 _empty(issues=(Issue(I1, "Bug", None, "closed", None, OLD, LATER),)), id="absent body and close_reason read as null"),
    pytest.param(_entry(issues=[_issue(status="bogus", close_reason="maybe")]),
                 _empty(issues=(Issue(I1, "Bug", None, "bogus", "maybe", OLD, LATER),)), id="values are left to the store to judge"),
    pytest.param(_entry(documents=[_document(content=None, content_hash="abc", source_path="docs/Notes.MD")]),
                 _empty(documents=(IncomingDocument(Document(D1, "Notes", "docs/Notes.MD", "Notes", "abc", OLD, LATER), None),)),
                 id="without content the file's content_hash is kept, and the stem of docs/Notes.MD is Notes"),
    pytest.param(_entry(documents=[_without(_document(), "content_hash")]),
                 _empty(documents=(IncomingDocument(Document(D1, "Notes", "docs/notes.md", "notes", NOTES_HASH, OLD, LATER),
                                                    "# Notes\n"),)),
                 id="with content the hash is recomputed and content_hash is not read"),
    pytest.param(_entry(comments=[_comment(), _comment(id=C2, entity_id="nothing")], tags=[{"entity_id": C1, "tag": "#Design"}]),
                 _empty(comments=(Comment(M1, C1, "claude", "a note", OLD), Comment(C2, "nothing", "claude", "a note", OLD)),
                        tags=(EntityTag(C1, "#Design"),)),
                 id="comments in file order and tags as given, not normalized"),
    pytest.param(_entry(refs=[{"src_id": C1, "dst_id": I1, "origin": "explicit"}, {"origin": "link"}, {"src_id": C1, "dst_id": GHOST},
                              {"origin": 5}]),
                 _empty(refs=(StoredRef(C1, I1, "explicit"), StoredRef(C1, GHOST, "explicit"))),
                 id="explicit and origin-less refs kept, any other origin skipped unchecked"),
    pytest.param({}, _empty(None), id="an entry with no project and no body key: no project, six empty lists"),
    pytest.param({"cards": [_node(C1, blockers=[{"id": GHOST}], parent_id="x", project={"id": "p"},
                                  children=[_node(C2, status="blocked", parent_id="y")])]},
                 _empty(None, cards=(_card(C1), _card(C2, C1, "todo"))),
                 id="a tree node's blockers, parent_id and project are ignored: the parent is its nesting, blocked reads todo"),
    pytest.param({"issues": [_issue()], "tags": [{"entity_id": I1, "tag": "x"}]},
                 _empty(None, issues=(Issue(I1, "Bug", None, "open", None, OLD, LATER),), tags=(EntityTag(I1, "x"),)),
                 id="format 1 body keys present are read, the absent ones are empty"),
])
def test_incoming_entry(entry, expected):
    assert incoming_entry(entry) == expected
