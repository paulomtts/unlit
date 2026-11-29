import pytest

from unlit.modules.board.application.logic.distinct_ids import require_distinct_ids
from unlit.modules.board.domain.errors import SnapshotMalformed
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry
from unlit.modules.board.domain.published import Card, Document, Issue, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
RECORD = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"


def _card(card_id: str, parent_id: str | None = None) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, "todo", parent_id, OLD, OLD), ())


def _issue(issue_id: str) -> Issue:
    return Issue(issue_id, "t", None, "open", None, OLD, OLD)


def _document(document_id: str) -> IncomingDocument:
    return IncomingDocument(Document(document_id, "n", "docs/n.md", "n", "h", OLD, OLD), None)


def _entry(cards=(), issues=(), documents=()) -> IncomingEntry:
    return IncomingEntry(RECORD, tuple(cards), tuple(issues), tuple(documents), (), (), ())


@pytest.mark.parametrize("entries", [
    pytest.param((_entry([_card(C1)], [_issue(C1)]),), id="a card id equal to an issue id"),
    pytest.param((_entry([_card(C1), _card(C1, C1)]),), id="a child repeating its parent"),
    pytest.param((_entry([_card(C1)], [], [_document(C1)]),), id="a card id equal to a document id"),
    pytest.param((_entry([_card(C1)]), _entry([], [], [_document(C1)])), id="an id repeated across two entries (brd snapshot.py:397)"),
])
def test_repeated_entity_ids_are_refused(entries):
    with pytest.raises(SnapshotMalformed) as raised:
        require_distinct_ids(entries)
    assert raised.value.detail == "snapshot contains duplicate ids"


def test_distinct_entity_ids_pass_within_and_across_entries():
    assert require_distinct_ids((_entry([_card(C1), _card(C2, C1)], [_issue(I1)]), _entry([], [], [_document(D1)]))) is None
